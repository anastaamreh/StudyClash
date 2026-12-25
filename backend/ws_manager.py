import asyncio
import json
import time
from typing import Dict, List, Optional

from fastapi import WebSocket
from sqlalchemy import func

from database import SessionLocal
from models import Question, Match, User, DiamondTransaction


QUESTION_TIME_LIMIT = 15.0
WARNING_TIME = 7.5


class PlayerSession:
    def __init__(self, user_id: int, username: str, websocket: WebSocket):
        self.user_id = user_id
        self.username = username
        self.websocket = websocket
        self.score = 0
        self.answered_current = False
        self.answer_correct = False
        self.answer_elapsed = None


class MatchRoom:
    def __init__(
        self,
        room_id: str,
        match_db_id: int,
        subject: str,
        question_count: int,
        p1: PlayerSession,
        p2: PlayerSession,
        questions: List[dict],
    ):
        self.room_id = room_id
        self.match_db_id = match_db_id
        self.subject = subject
        self.question_count = question_count
        self.p1 = p1
        self.p2 = p2
        self.questions = questions
        self.current_index = 0
        self.question_start_ts = 0.0
        self.active = True
        self.finish_lock = asyncio.Lock()

    def get_player(self, user_id: int) -> Optional[PlayerSession]:
        if self.p1.user_id == user_id:
            return self.p1
        if self.p2.user_id == user_id:
            return self.p2
        return None

    def get_opponent(self, user_id: int) -> Optional[PlayerSession]:
        if self.p1.user_id == user_id:
            return self.p2
        if self.p2.user_id == user_id:
            return self.p1
        return None

    async def send_to(self, player: PlayerSession, payload: dict):
        try:
            await player.websocket.send_text(json.dumps(payload))
        except Exception:
            pass

    async def broadcast(self, payload: dict):
        await asyncio.gather(
            self.send_to(self.p1, payload),
            self.send_to(self.p2, payload),
        )


class MatchmakingManager:
    def __init__(self):
        self.queues: Dict[str, List[PlayerSession]] = {}
        self.rooms: Dict[str, MatchRoom] = {}
        self.user_room: Dict[int, str] = {}
        self.queue_lock = asyncio.Lock()

    def _queue_key(self, subject: str, difficulty: str = 'medium') -> str:
        return f'{subject}:{difficulty}'

    def _load_questions(self, subject: str, count: int, difficulty: str = "medium") -> List[dict]:
        db = SessionLocal()
        try:
            rows = (
                db.query(Question)
                .filter(
                    Question.subject == subject,
                    Question.difficulty == difficulty,
                    Question.is_active == True
                )
                .order_by(func.random())
                .limit(count)
                .all()
            )

            return [
                {
                    "id": q.id,
                    "subject": q.subject,
                    "question_text": q.question_text,
                    "options": q.options,
                    "correct_index": q.correct_index,
                    "difficulty": q.difficulty,
                }
                for q in rows
            ]
        finally:
            db.close()

    async def join_queue(
        self,
        subject: str,
        count: int,
        player: PlayerSession,
        difficulty: str = "medium"
    ):
        key = self._queue_key(subject, difficulty)

        await player.websocket.send_text(json.dumps({
            "type": "queued",
            "subject": subject,
            "difficulty": difficulty,
            "question_count": count,
        }))

        opponent = None

        async with self.queue_lock:
            queue = self.queues.setdefault(key, [])

            queue[:] = [
                queued for queued in queue
                if queued.user_id != player.user_id
            ]

            if player.user_id in self.user_room:
                await player.websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "You are already in a match."
                }))
                return

            for index, queued in enumerate(queue):
                if queued.user_id != player.user_id:
                    opponent = queue.pop(index)
                    break

            if opponent is None:
                queue.append(player)
                return

        # The two players may choose different question counts.
        # The smaller count is used for their shared match.
        shared_count = min(count, self._get_queued_count(opponent, subject, count))

        await self._create_room(subject, shared_count, opponent, player, difficulty)

    def _get_queued_count(
        self,
        opponent: PlayerSession,
        subject: str,
        fallback: int
    ) -> int:
        # The queued count is stored on the session when the player joins.
        return getattr(opponent, "requested_count", fallback)

    async def _create_room(
        self,
        subject: str,
        count: int,
        p1: PlayerSession,
        p2: PlayerSession,
        difficulty: str = "medium"
    ):
        db = SessionLocal()
        room = None

        try:
            # Lock users in a consistent order to avoid deadlocks.
            user_ids = sorted([p1.user_id, p2.user_id])

            locked_users = (
                db.query(User)
                .filter(User.id.in_(user_ids))
                .order_by(User.id.asc())
                .with_for_update()
                .all()
            )

            users_by_id = {user.id: user for user in locked_users}
            user1 = users_by_id.get(p1.user_id)
            user2 = users_by_id.get(p2.user_id)

            if not user1 or not user2:
                await self._send_pair_error(
                    p1, p2, "A player account could not be found."
                )
                return

            if user1.diamonds < 1 or user2.diamonds < 1:
                await self._send_pair_error(
                    p1,
                    p2,
                    "A player does not have enough diamonds. No diamonds were deducted."
                )
                return

            questions = self._load_questions(subject, count, difficulty)

            if len(questions) < count:
                await self._send_pair_error(
                    p1,
                    p2,
                    "Not enough questions are available. No diamonds were deducted."
                )
                return

            session_key = (
                f"human_{min(p1.user_id, p2.user_id)}_"
                f"{max(p1.user_id, p2.user_id)}_{time.time_ns()}"
            )

            match = Match(
                session_key=session_key,
                subject=subject,
                mode="human",
                question_count=count,
                player1_id=p1.user_id,
                player2_id=p2.user_id,
                player1_score=0,
                player2_score=0,
                status="playing",
            )

            db.add(match)
            db.flush()

            user1.diamonds -= 1
            user2.diamonds -= 1

            db.add(DiamondTransaction(
                user_id=user1.id,
                amount=-1,
                reason="match_entry",
                reference_id=str(match.id),
            ))

            db.add(DiamondTransaction(
                user_id=user2.id,
                amount=-1,
                reason="match_entry",
                reference_id=str(match.id),
            ))

            db.commit()

            room_id = f"{p1.user_id}_{p2.user_id}_{match.id}"

            room = MatchRoom(
                room_id=room_id,
                match_db_id=match.id,
                subject=subject,
                question_count=count,
                p1=p1,
                p2=p2,
                questions=questions,
            )

            self.rooms[room_id] = room
            self.user_room[p1.user_id] = room_id
            self.user_room[p2.user_id] = room_id

        except Exception:
            db.rollback()
            await self._send_pair_error(
                p1,
                p2,
                "Could not start the match. No diamonds were deducted."
            )
            return
        finally:
            db.close()

        if room is not None:
            await room.broadcast({
                "type": "match_found",
                "room_id": room.room_id,
                "match_id": room.match_db_id,
                "subject": room.subject,
                "total_questions": room.question_count,
                "players": [
                    {"id": p1.user_id, "username": p1.username},
                    {"id": p2.user_id, "username": p2.username},
                ],
                "questions": room.questions,
                "diamonds_charged": 1,
            })

            asyncio.create_task(self._run_room(room))

    async def _send_pair_error(
        self,
        p1: PlayerSession,
        p2: PlayerSession,
        message: str
    ):
        payload = {
            "type": "error",
            "message": message,
            "diamonds_charged": 0,
        }

        await asyncio.gather(
            self._safe_send(p1, payload),
            self._safe_send(p2, payload),
        )

    async def _safe_send(self, player: PlayerSession, payload: dict):
        try:
            await player.websocket.send_text(json.dumps(payload))
        except Exception:
            pass

    async def _run_room(self, room: MatchRoom):
        await asyncio.sleep(1.0)

        for index, question in enumerate(room.questions):
            if not room.active:
                break

            room.current_index = index
            room.p1.answered_current = False
            room.p2.answered_current = False
            room.p1.answer_correct = False
            room.p2.answer_correct = False
            room.p1.answer_elapsed = None
            room.p2.answer_elapsed = None
            room.question_start_ts = time.time()

            await room.broadcast({
                "type": "question",
                "index": index,
                "total": len(room.questions),
                "time_limit": QUESTION_TIME_LIMIT,
                "warning_time": WARNING_TIME,
                "question_text": question["question_text"],
                "options": question["options"],
            })

            while room.active:
                elapsed = time.time() - room.question_start_ts

                if (
                    room.p1.answered_current and
                    room.p2.answered_current
                ):
                    break

                if elapsed >= QUESTION_TIME_LIMIT:
                    break

                await asyncio.sleep(0.1)

            if not room.active:
                break

            self._score_question(room)

            await room.broadcast({
                "type": "question_result",
                "index": index,
                "correct_index": question["correct_index"],
                "scores": {
                    str(room.p1.user_id): room.p1.score,
                    str(room.p2.user_id): room.p2.score,
                },
            })

            await asyncio.sleep(1.2)

        if room.active:
            await self.finish_room(room, disconnected_user_id=None)

    def _score_question(self, room: MatchRoom):
        p1 = room.p1
        p2 = room.p2

        p1_correct = (
            p1.answered_current and p1.answer_correct
        )
        p2_correct = (
            p2.answered_current and p2.answer_correct
        )

        if p1_correct and not p2_correct:
            p1.score += 1
        elif p2_correct and not p1_correct:
            p2.score += 1
        elif p1_correct and p2_correct:
            if p1.answer_elapsed < p2.answer_elapsed:
                p1.score += 1
            elif p2.answer_elapsed < p1.answer_elapsed:
                p2.score += 1
            else:
                p1.score += 1
                p2.score += 1

    async def handle_answer(self, user_id: int, chosen_index: int):
        room_id = self.user_room.get(user_id)

        if not room_id:
            return

        room = self.rooms.get(room_id)

        if not room or not room.active:
            return

        player = room.get_player(user_id)

        if not player or player.answered_current:
            return

        elapsed = time.time() - room.question_start_ts

        if elapsed > QUESTION_TIME_LIMIT:
            return

        question = room.questions[room.current_index]

        player.answered_current = True
        player.answer_elapsed = elapsed
        player.answer_correct = (
            chosen_index == question["correct_index"]
        )

        await room.broadcast({
            "type": "player_answered",
            "user_id": user_id,
            "scores": {
                str(room.p1.user_id): room.p1.score,
                str(room.p2.user_id): room.p2.score,
            },
        })

    async def handle_disconnect(self, user_id: int):
        async with self.queue_lock:
            for key in list(self.queues.keys()):
                self.queues[key] = [
                    player for player in self.queues[key]
                    if player.user_id != user_id
                ]

        room_id = self.user_room.get(user_id)

        if room_id and room_id in self.rooms:
            room = self.rooms[room_id]

            if room.active:
                await self.finish_room(
                    room,
                    disconnected_user_id=user_id
                )

    async def finish_room(
        self,
        room: MatchRoom,
        disconnected_user_id: Optional[int]
    ):
        async with room.finish_lock:
            if not room.active:
                return

            room.active = False

            winner_id = None

            if disconnected_user_id is not None:
                opponent = room.get_opponent(disconnected_user_id)
                winner_id = opponent.user_id if opponent else None
            elif room.p1.score > room.p2.score:
                winner_id = room.p1.user_id
            elif room.p2.score > room.p1.score:
                winner_id = room.p2.user_id

            self._save_match_result(room, winner_id)

            await room.broadcast({
                "type": "match_over",
                "match_id": room.match_db_id,
                "winner_id": winner_id,
                "disconnected_user_id": disconnected_user_id,
                "scores": {
                    str(room.p1.user_id): room.p1.score,
                    str(room.p2.user_id): room.p2.score,
                },
            })

            self.user_room.pop(room.p1.user_id, None)
            self.user_room.pop(room.p2.user_id, None)
            self.rooms.pop(room.room_id, None)

    def _save_match_result(
        self,
        room: MatchRoom,
        winner_id: Optional[int]
    ):
        db = SessionLocal()

        try:
            match = (
                db.query(Match)
                .filter(Match.id == room.match_db_id)
                .with_for_update()
                .first()
            )

            if not match or match.status != "playing":
                return

            user_ids = sorted([
                room.p1.user_id,
                room.p2.user_id
            ])

            users = (
                db.query(User)
                .filter(User.id.in_(user_ids))
                .order_by(User.id.asc())
                .with_for_update()
                .all()
            )

            users_by_id = {user.id: user for user in users}
            user1 = users_by_id.get(room.p1.user_id)
            user2 = users_by_id.get(room.p2.user_id)

            match.player1_score = room.p1.score
            match.player2_score = room.p2.score
            match.winner_id = winner_id
            match.status = "completed"

            if user1 and user2:
                if winner_id == user1.id:
                    user1.human_rating += 25
                    user2.human_rating = max(
                        0, user2.human_rating - 15
                    )
                elif winner_id == user2.id:
                    user2.human_rating += 25
                    user1.human_rating = max(
                        0, user1.human_rating - 15
                    )

            # Diamonds were already deducted when the match started.
            # Never deduct them again here.
            db.commit()

        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


manager = MatchmakingManager()
