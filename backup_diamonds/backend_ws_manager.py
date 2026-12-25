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

class MatchRoom:
    def __init__(self, room_id: str, subject: str, question_count: int, p1: PlayerSession, p2: PlayerSession, questions: List[dict]):
        self.room_id = room_id
        self.subject = subject
        self.question_count = question_count
        self.p1 = p1
        self.p2 = p2
        self.questions = questions
        self.current_index = 0
        self.question_start_ts = 0.0
        self.active = True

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

    async def broadcast(self, payload: dict):
        data = json.dumps(payload)
        for p in (self.p1, self.p2):
            try:
                await p.websocket.send_text(data)
            except Exception:
                pass

class MatchmakingManager:
    def __init__(self):
        self.queues: Dict[str, List[PlayerSession]] = {}
        self.rooms: Dict[str, MatchRoom] = {}
        self.user_room: Dict[int, str] = {}

    def _queue_key(self, subject: str, count: int) -> str:
        return f"{subject}:{count}"

    def _load_questions(self, subject: str, count: int) -> List[dict]:
        db = SessionLocal()
        try:
            rows = (
                db.query(Question)
                .filter(Question.subject == subject, Question.is_active == True)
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

    async def join_queue(self, subject: str, count: int, player: PlayerSession):
        key = self._queue_key(subject, count)
        if key not in self.queues:
            self.queues[key] = []

        self.queues[key] = [p for p in self.queues[key] if p.user_id != player.user_id]
        self.queues[key].append(player)

        await player.websocket.send_text(json.dumps({
            "type": "queued",
            "subject": subject,
            "question_count": count,
        }))

        if len(self.queues[key]) >= 2:
            p1 = self.queues[key].pop(0)
            p2 = self.queues[key].pop(0)
            questions = self._load_questions(subject, count)
            room_id = f"{p1.user_id}_{p2.user_id}_{int(time.time())}"
            room = MatchRoom(room_id, subject, len(questions), p1, p2, questions)
            self.rooms[room_id] = room
            self.user_room[p1.user_id] = room_id
            self.user_room[p2.user_id] = room_id

            await room.broadcast({
                "type": "match_found",
                "room_id": room_id,
                "subject": subject,
                "total_questions": len(questions),
                "players": [
                    {"id": p1.user_id, "username": p1.username},
                    {"id": p2.user_id, "username": p2.username},
                ],
            })
            asyncio.create_task(self._run_room(room))

    async def _run_room(self, room: MatchRoom):
        await asyncio.sleep(1.5)
        for idx, q in enumerate(room.questions):
            if not room.active:
                break
            room.current_index = idx
            room.p1.answered_current = False
            room.p2.answered_current = False
            room.question_start_ts = time.time()

            await room.broadcast({
                "type": "question",
                "index": idx,
                "total": len(room.questions),
                "time_limit": QUESTION_TIME_LIMIT,
                "warning_time": WARNING_TIME,
                "question_text": q["question_text"],
                "options": q["options"],
            })

            elapsed = 0.0
            while elapsed < QUESTION_TIME_LIMIT and room.active:
                if room.p1.answered_current and room.p2.answered_current:
                    break
                await asyncio.sleep(0.2)
                elapsed = time.time() - room.question_start_ts

            if room.active:
                await room.broadcast({
                    "type": "question_result",
                    "index": idx,
                    "correct_index": q["correct_index"],
                    "scores": {
                        str(room.p1.user_id): room.p1.score,
                        str(room.p2.user_id): room.p2.score,
                    },
                })
                await asyncio.sleep(1.2)

        if room.active:
            await self.finish_room(room, disconnected_user_id=None)

    async def handle_answer(self, user_id: int, chosen_index: int):
        room_id = self.user_room.get(user_id)
        if not room_id or room_id not in self.rooms:
            return
        room = self.rooms[room_id]
        if not room.active:
            return

        player = room.get_player(user_id)
        if not player or player.answered_current:
            return

        elapsed = time.time() - room.question_start_ts
        if elapsed > QUESTION_TIME_LIMIT:
            return

        player.answered_current = True
        current_q = room.questions[room.current_index]
        is_correct = chosen_index == current_q["correct_index"]
        if is_correct:
            speed_bonus = max(0, int((QUESTION_TIME_LIMIT - elapsed) * 2))
            player.score += 10 + speed_bonus

        await room.broadcast({
            "type": "player_answered",
            "user_id": user_id,
            "scores": {
                str(room.p1.user_id): room.p1.score,
                str(room.p2.user_id): room.p2.score,
            },
        })

    async def handle_disconnect(self, user_id: int):
        for key in list(self.queues.keys()):
            self.queues[key] = [p for p in self.queues[key] if p.user_id != user_id]

        room_id = self.user_room.get(user_id)
        if room_id and room_id in self.rooms:
            room = self.rooms[room_id]
            if room.active:
                await self.finish_room(room, disconnected_user_id=user_id)

    async def finish_room(self, room: MatchRoom, disconnected_user_id: Optional[int]):
        room.active = False
        winner_id = None
        if disconnected_user_id is not None:
            opp = room.get_opponent(disconnected_user_id)
            winner_id = opp.user_id if opp else None
        elif room.p1.score > room.p2.score:
            winner_id = room.p1.user_id
        elif room.p2.score > room.p1.score:
            winner_id = room.p2.user_id

        self._save_match_result(room, winner_id)

        await room.broadcast({
            "type": "match_over",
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

    def _save_match_result(self, room: MatchRoom, winner_id: Optional[int]):
        db = SessionLocal()
        try:
            u1 = db.query(User).filter(User.id == room.p1.user_id).first()
            u2 = db.query(User).filter(User.id == room.p2.user_id).first()
            if u1 and u2:
                if u1.diamonds >= 1:
                    u1.diamonds -= 1
                if u2.diamonds >= 1:
                    u2.diamonds -= 1

                if winner_id == u1.id:
                    u1.human_rating += 25
                    u2.human_rating = max(0, u2.human_rating - 15)
                elif winner_id == u2.id:
                    u2.human_rating += 25
                    u1.human_rating = max(0, u1.human_rating - 15)

                match = Match(
                    subject=room.subject,
                    mode="human",
                    question_count=room.question_count,
                    player1_id=u1.id,
                    player2_id=u2.id,
                    player1_score=room.p1.score,
                    player2_score=room.p2.score,
                    winner_id=winner_id,
                    status="completed",
                )
                db.add(match)
                db.flush()

                db.add(DiamondTransaction(user_id=u1.id, amount=-1, reason="match_entry", reference_id=str(match.id)))
                db.add(DiamondTransaction(user_id=u2.id, amount=-1, reason="match_entry", reference_id=str(match.id)))
                db.commit()
        finally:
            db.close()

manager = MatchmakingManager()
