import os
import json
import random
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

import jwt
from fastapi.middleware.cors import CORSMiddleware
from fastapi import (
    BackgroundTasks,
    FastAPI, Depends, HTTPException, Query, WebSocket,
    WebSocketDisconnect, Header, Request
)
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db, Base, engine, SessionLocal
from models import User, Question, Match, DiamondTransaction, PasswordResetToken
from auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, JWT_SECRET, JWT_ALGORITHM
)
from ws_manager import manager, PlayerSession

Base.metadata.create_all(bind=engine)

app = FastAPI(title="StudyClash API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FIXED_DIFFICULTIES = ("easy", "medium", "hard")

FIXED_SUBJECTS = [
    "Medicine",
    "Biology",
    "Chemistry",
    "Physics",
    "Mathematics",
    "Computer Science",
    "Geography",
    "Astronomy",
    "History",
    "Psychology",
]


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class StartAIMatchRequest(BaseModel):
    subject: str
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question_count: Literal[5, 10, 20]
    session_key: str = Field(min_length=16, max_length=64)


class MatchSubmitRequest(BaseModel):
    match_id: int
    subject: str
    mode: Literal["ai"]
    question_count: Literal[5, 10, 20]
    player1_score: int = Field(ge=0)
    player2_score: int = Field(ge=0)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=6, max_length=128)


@app.get("/")
def read_root():
    return {
        "status": "ok",
        "project": "StudyClash",
        "message": "Backend is running successfully!",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/subjects")
def get_subjects():
    return {"subjects": FIXED_SUBJECTS}


@app.post("/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(
        (User.email == payload.email) |
        (User.username == payload.username)
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Username or email already exists"
        )

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        diamonds=30,
        human_rating=1000,
        ai_rating=1000,
    )

    try:
        db.add(user)
        db.flush()

        db.add(DiamondTransaction(
            user_id=user.id,
            amount=30,
            reason="welcome_bonus",
            reference_id="registration",
        ))

        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise

    token = create_access_token(user.id, user.username)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "diamonds": user.diamonds,
            "human_rating": user.human_rating,
            "ai_rating": user.ai_rating,
        },
    }


@app.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()

    if not user or not verify_password(
        payload.password, user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id, user.username)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "diamonds": user.diamonds,
            "human_rating": user.human_rating,
            "ai_rating": user.ai_rating,
        },
    }


@app.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "diamonds": current_user.diamonds,
        "human_rating": current_user.human_rating,
        "ai_rating": current_user.ai_rating,
    }


@app.get("/questions")
def get_questions(
    subject: str = Query(...),
    difficulty: str = Query("medium"),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    if subject not in FIXED_SUBJECTS:
        raise HTTPException(status_code=400, detail="Invalid subject")

    items = (
        db.query(Question)
        .filter(
            Question.subject == subject,
            Question.difficulty == difficulty,
            Question.is_active == True
        )
        .order_by(func.random())
        .limit(limit)
        .all()
    )

    return {
        "subject": subject,
        "count": len(items),
        "questions": [
            {
                "id": q.id,
                "subject": q.subject,
                "question_text": q.question_text,
                "options": q.options,
                "correct_index": q.correct_index,
                "difficulty": q.difficulty,
            }
            for q in items
        ],
    }


@app.post("/matches/start-ai")
def start_ai_match(
    payload: StartAIMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.subject not in FIXED_SUBJECTS:
        raise HTTPException(status_code=400, detail="Invalid subject")

    # Lock the user row so two simultaneous requests cannot charge twice.
    user = (
        db.query(User)
        .filter(User.id == current_user.id)
        .with_for_update()
        .first()
    )

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # A retry using the same session key returns the existing match.
    existing = (
        db.query(Match)
        .filter(Match.session_key == payload.session_key)
        .first()
    )

    if existing:
        if existing.player1_id != user.id or existing.mode != "ai":
            raise HTTPException(
                status_code=409,
                detail="Session key already used"
            )

        return {
            "match_id": existing.id,
            "diamonds": user.diamonds,
            "status": existing.status,
            "already_started": True,
        }

    if user.diamonds < 1:
        raise HTTPException(
            status_code=402,
            detail="Insufficient diamonds"
        )

    available_questions = (
        db.query(Question)
        .filter(
            Question.subject == payload.subject,
            Question.difficulty == payload.difficulty,
            Question.is_active == True
        )
        .count()
    )

    if available_questions < payload.question_count:
        raise HTTPException(
            status_code=409,
            detail="Not enough active questions for this match"
        )

    try:
        user.diamonds -= 1

        match = Match(
            session_key=payload.session_key,
            subject=payload.subject,
            mode="ai",
            question_count=payload.question_count,
            player1_id=user.id,
            player2_id=None,
            player1_score=0,
            player2_score=0,
            status="playing",
        )

        db.add(match)
        db.flush()

        db.add(DiamondTransaction(
            user_id=user.id,
            amount=-1,
            reason="match_entry",
            reference_id=str(match.id),
        ))

        db.commit()
        db.refresh(match)
        db.refresh(user)

    except Exception:
        db.rollback()
        raise

    return {
        "match_id": match.id,
        "diamonds": user.diamonds,
        "status": match.status,
        "already_started": False,
    }


@app.post("/matches/submit")
def submit_match(
    payload: MatchSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = (
        db.query(Match)
        .filter(
            Match.id == payload.match_id,
            Match.player1_id == current_user.id,
            Match.mode == "ai",
        )
        .with_for_update()
        .first()
    )

    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    if match.status == "completed":
        raise HTTPException(
            status_code=409,
            detail="Match has already been completed"
        )

    if match.status != "playing":
        raise HTTPException(
            status_code=409,
            detail="Match cannot be completed"
        )

    if (
        match.subject != payload.subject or
        match.question_count != payload.question_count
    ):
        raise HTTPException(
            status_code=400,
            detail="Match details do not match"
        )

    winner_id = None
    delta = 0

    if payload.player1_score > payload.player2_score:
        winner_id = current_user.id
        delta = 25
    elif payload.player1_score < payload.player2_score:
        delta = -15

    user = (
        db.query(User)
        .filter(User.id == current_user.id)
        .with_for_update()
        .first()
    )

    user.ai_rating = max(0, user.ai_rating + delta)

    match.player1_score = payload.player1_score
    match.player2_score = payload.player2_score
    match.winner_id = winner_id
    match.status = "completed"

    db.commit()
    db.refresh(user)

    return {
        "match_id": match.id,
        "diamonds": user.diamonds,
        "human_rating": user.human_rating,
        "ai_rating": user.ai_rating,
        "rating_delta": delta,
    }


@app.get("/diamonds/history")
def get_diamond_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transactions = (
        db.query(DiamondTransaction)
        .filter(DiamondTransaction.user_id == current_user.id)
        .order_by(DiamondTransaction.created_at.desc())
        .limit(50)
        .all()
    )

    return {
        "diamonds": current_user.diamonds,
        "transactions": [
            {
                "id": tx.id,
                "amount": tx.amount,
                "reason": tx.reason,
                "reference_id": tx.reference_id,
                "created_at": tx.created_at,
            }
            for tx in transactions
        ],
    }


@app.get("/leaderboard/human")
def get_human_leaderboard(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    users = (
        db.query(User)
        .order_by(User.human_rating.desc(), User.id.asc())
        .limit(limit)
        .all()
    )

    return {
        "mode": "human",
        "leaderboard": [
            {"rank": i + 1, "username": user.username,
             "rating": user.human_rating}
            for i, user in enumerate(users)
        ],
    }


@app.get("/leaderboard/ai")
def get_ai_leaderboard(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    users = (
        db.query(User)
        .order_by(User.ai_rating.desc(), User.id.asc())
        .limit(limit)
        .all()
    )

    return {
        "mode": "ai",
        "leaderboard": [
            {"rank": i + 1, "username": user.username,
             "rating": user.ai_rating}
            for i, user in enumerate(users)
        ],
    }


@app.websocket("/ws/match")
async def websocket_match(
    websocket: WebSocket,
    token: str = Query(...),
    subject: str = Query(...),
    count: int = Query(5),
    difficulty: str = Query("medium"),
):
    if subject not in FIXED_SUBJECTS or count not in (5, 10, 20) or difficulty not in FIXED_DIFFICULTIES:
        await websocket.close(code=1008)
        return

    try:
        token_payload = jwt.decode(
            token, JWT_SECRET, algorithms=[JWT_ALGORITHM]
        )
        user_id = int(token_payload.get("sub"))
    except Exception:
        await websocket.close(code=1008)
        return

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            await websocket.close(code=1008)
            return
        username = user.username
    finally:
        db.close()

    await websocket.accept()
    player = PlayerSession(
        user_id=user_id,
        username=username,
        websocket=websocket
    )

    try:
        await manager.join_queue(
            subject=subject,
            count=count,
            player=player,
            difficulty=difficulty
        )

        while True:
            raw = await websocket.receive_text()
            message = json.loads(raw)

            if message.get("type") == "answer":
                await manager.handle_answer(
                    user_id=user_id,
                    chosen_index=int(message.get("chosen_index", -1))
                )

    except WebSocketDisconnect:
        await manager.handle_disconnect(user_id)
    except Exception:
        await manager.handle_disconnect(user_id)


def send_reset_email(to_email: str, code: str):
    api_key = os.getenv("BREVO_API_KEY")

    if not api_key:
        print("[BREVO_MISSING_KEY] Email service is not configured.")
        return

    payload = {
        "sender": {
            "name": "StudyClash",
            "email": "studyclash9@gmail.com"
        },
        "to": [{"email": to_email}],
        "subject": "StudyClash - Password Reset Code",
        "htmlContent": (
            "<div style='font-family:sans-serif;'>"
            "<h2>StudyClash Password Reset</h2>"
            "<p>Your 6-digit reset code is:</p>"
            f"<h1 style='letter-spacing:4px;'>{code}</h1>"
            "<p>This code expires in 15 minutes.</p>"
            "</div>"
        ),
    }

    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            print(f"[BREVO_OK] status={response.status}")
    except Exception as error:
        print(f"[BREVO_ERROR] {error}")
        raise HTTPException(
            status_code=502,
            detail="Could not send password reset email"
        )


@app.post("/auth/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == payload.email).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="No account found with this email."
        )

    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used == False,
    ).update({"used": True})

    code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

    reset_entry = PasswordResetToken(
        user_id=user.id,
        code=code,
        expires_at=expires_at,
        used=False,
    )

    db.add(reset_entry)
    db.commit()

    background_tasks.add_task(send_reset_email, user.email, code)

    return {
        "message": "If this email exists, a 6-digit reset code has been generated."
    }


@app.post("/auth/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == payload.email).first()

    if not user:
        raise HTTPException(
            status_code=400,
            detail="Invalid email or reset code"
        )

    token_row = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.code == payload.code,
            PasswordResetToken.used == False,
        )
        .order_by(PasswordResetToken.created_at.desc())
        .first()
    )

    if not token_row:
        raise HTTPException(
            status_code=400,
            detail="Invalid or already used reset code"
        )

    now = datetime.now(timezone.utc)
    expires = token_row.expires_at

    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if expires < now:
        token_row.used = True
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Reset code expired"
        )

    user.password_hash = hash_password(payload.new_password)
    token_row.used = True
    db.commit()

    return {"message": "Password updated successfully"}


REVENUECAT_WEBHOOK_SECRET = os.getenv(
    "REVENUECAT_WEBHOOK_SECRET",
    "CHANGE_ME_TO_A_STRONG_SECRET"
)

DIAMOND_PACK_MAP = {
    "diamonds_30": 30,
    "diamonds_80": 80,
    "diamonds_180": 180,
    "diamonds_400": 400,
    "diamonds_900": 900,
    "diamonds_2200": 2200,
    "diamonds_5000": 5000,
}


@app.post("/webhooks/revenuecat")
async def revenuecat_webhook(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    if (
        not REVENUECAT_WEBHOOK_SECRET or
        REVENUECAT_WEBHOOK_SECRET == "CHANGE_ME_TO_A_STRONG_SECRET"
    ):
        raise HTTPException(
            status_code=500,
            detail="Webhook secret not configured on server"
        )

    expected = f"Bearer {REVENUECAT_WEBHOOK_SECRET}"

    if authorization != expected:
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook secret"
        )

    payload = await request.json()
    event = payload.get("event", {})
    event_type = event.get("type", "")
    app_user_id = event.get("app_user_id")
    product_id = event.get("product_id", "")
    transaction_id = event.get("transaction_id") or event.get("id")
    expiration_ms = event.get("expiration_at_ms")

    if not app_user_id:
        return {"status": "ignored", "reason": "missing app_user_id"}

    try:
        user_id = int(app_user_id)
    except (ValueError, TypeError):
        return {"status": "ignored", "reason": "invalid user_id format"}

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .with_for_update()
        .first()
    )

    if not user:
        return {"status": "ignored", "reason": "user not found"}

    if transaction_id and event_type in (
        "INITIAL_PURCHASE", "RENEWAL", "NON_RENEWING_PURCHASE"
    ):
        existing_transaction = (
            db.query(DiamondTransaction)
            .filter(
                DiamondTransaction.reference_id == str(transaction_id)
            )
            .first()
        )

        if existing_transaction:
            return {
                "status": "duplicate",
                "transaction_id": transaction_id
            }

    if (
        event_type == "NON_RENEWING_PURCHASE" and
        product_id in DIAMOND_PACK_MAP
    ):
        amount = DIAMOND_PACK_MAP[product_id]
        user.diamonds += amount

        db.add(DiamondTransaction(
            user_id=user.id,
            amount=amount,
            reason=f"iap_{product_id}",
            reference_id=str(transaction_id) if transaction_id else None,
        ))

        db.commit()

        return {
            "status": "ok",
            "credited_diamonds": amount,
            "new_balance": user.diamonds
        }

    if event_type in (
        "INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION"
    ):
        user.is_premium = True

        if "annual" in product_id or "year" in product_id:
            user.subscription_plan = "annual"
        else:
            user.subscription_plan = "monthly"

        if expiration_ms:
            user.subscription_expires_at = datetime.fromtimestamp(
                expiration_ms / 1000,
                tz=timezone.utc
            )

        user.diamonds += 250

        db.add(DiamondTransaction(
            user_id=user.id,
            amount=250,
            reason=f"sub_{user.subscription_plan}",
            reference_id=str(transaction_id) if transaction_id else None,
        ))

        db.commit()

        return {
            "status": "ok",
            "plan": user.subscription_plan,
            "new_balance": user.diamonds
        }

    if event_type in ("EXPIRATION", "REFUND"):
        user.is_premium = False
        user.subscription_plan = "free"
        db.commit()
        return {"status": "ok", "plan": "free"}

    return {"status": "ignored", "event_type": event_type}



@app.delete("/auth/me")
def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(PasswordResetToken).filter(PasswordResetToken.user_id == current_user.id).delete(synchronize_session=False)
    db.query(DiamondTransaction).filter(DiamondTransaction.user_id == current_user.id).delete(synchronize_session=False)
    db.query(Match).filter(
        (Match.player1_id == current_user.id) | (Match.player2_id == current_user.id)
    ).delete(synchronize_session=False)
    db.query(Match).filter(Match.winner_id == current_user.id).update(
        {Match.winner_id: None}, synchronize_session=False
    )
    db.delete(current_user)
    db.commit()
    return {"status": "deleted", "message": "Account and personal data permanently deleted."}
