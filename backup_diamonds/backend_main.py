from typing import Literal, Optional
from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db, Base, engine
from models import User, Question, Match, DiamondTransaction
from auth import hash_password, verify_password, create_access_token, get_current_user

Base.metadata.create_all(bind=engine)

FIXED_SUBJECTS = [
    "Physics",
    "Chemistry",
    "Biology",
    "Mathematics",
    "Computer Science",
    "Medicine",
    "Engineering",
    "Law",
    "Economics",
    "Psychology",
]

app = FastAPI(title="StudyClash API", version="1.0.0")

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class MatchSubmitRequest(BaseModel):
    subject: str
    mode: Literal["human", "ai"]
    question_count: Literal[5, 10, 20]
    player1_score: int = Field(ge=0)
    player2_score: int = Field(ge=0)
    player2_id: Optional[int] = None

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
    if db.query(User).filter((User.email == payload.email) | (User.username == payload.username)).first():
        raise HTTPException(status_code=400, detail="Username or email already exists")
    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        diamonds=10,
        human_rating=1000,
        ai_rating=1000,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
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
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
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
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    if subject not in FIXED_SUBJECTS:
        raise HTTPException(status_code=400, detail="Invalid subject")
    items = (
        db.query(Question)
        .filter(Question.subject == subject, Question.is_active == True)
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

@app.post("/matches/submit")
def submit_match(
    payload: MatchSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.subject not in FIXED_SUBJECTS:
        raise HTTPException(status_code=400, detail="Invalid subject")
    if current_user.diamonds < 1:
        raise HTTPException(status_code=402, detail="Insufficient diamonds")

    current_user.diamonds -= 1

    winner_id = None
    delta = 0
    if payload.player1_score > payload.player2_score:
        winner_id = current_user.id
        delta = 25
    elif payload.player1_score < payload.player2_score:
        winner_id = payload.player2_id
        delta = -15

    if payload.mode == "human":
        current_user.human_rating = max(0, current_user.human_rating + delta)
    else:
        current_user.ai_rating = max(0, current_user.ai_rating + delta)

    match = Match(
        subject=payload.subject,
        mode=payload.mode,
        question_count=payload.question_count,
        player1_id=current_user.id,
        player2_id=payload.player2_id,
        player1_score=payload.player1_score,
        player2_score=payload.player2_score,
        winner_id=winner_id,
        status="completed",
    )
    db.add(match)
    db.flush()

    tx = DiamondTransaction(
        user_id=current_user.id,
        amount=-1,
        reason="match_entry",
        reference_id=str(match.id),
    )
    db.add(tx)
    db.commit()
    db.refresh(current_user)

    return {
        "match_id": match.id,
        "diamonds": current_user.diamonds,
        "human_rating": current_user.human_rating,
        "ai_rating": current_user.ai_rating,
        "rating_delta": delta,
    }

@app.get("/diamonds/history")
def get_diamond_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    txs = (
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
                "id": t.id,
                "amount": t.amount,
                "reason": t.reason,
                "reference_id": t.reference_id,
                "created_at": t.created_at,
            }
            for t in txs
        ],
    }

@app.get("/leaderboard/human")
def get_human_leaderboard(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)):
    users = (
        db.query(User)
        .order_by(User.human_rating.desc(), User.id.asc())
        .limit(limit)
        .all()
    )
    return {
        "mode": "human",
        "leaderboard": [
            {"rank": i + 1, "username": u.username, "rating": u.human_rating}
            for i, u in enumerate(users)
        ],
    }

@app.get("/leaderboard/ai")
def get_ai_leaderboard(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)):
    users = (
        db.query(User)
        .order_by(User.ai_rating.desc(), User.id.asc())
        .limit(limit)
        .all()
    )
    return {
        "mode": "ai",
        "leaderboard": [
            {"rank": i + 1, "username": u.username, "rating": u.ai_rating}
            for i, u in enumerate(users)
        ],
    }

import json
import jwt
from fastapi import WebSocket, WebSocketDisconnect
from auth import JWT_SECRET, JWT_ALGORITHM
from database import SessionLocal
from ws_manager import manager, PlayerSession

@app.websocket("/ws/match")
async def websocket_match(
    websocket: WebSocket,
    token: str = Query(...),
    subject: str = Query(...),
    count: int = Query(5),
):
    if subject not in FIXED_SUBJECTS or count not in (5, 10, 20):
        await websocket.close(code=1008)
        return

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = int(payload.get("sub"))
    except Exception:
        await websocket.close(code=1008)
        return

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.diamonds < 1:
            await websocket.close(code=1008)
            return
        username = user.username
    finally:
        db.close()

    await websocket.accept()
    player = PlayerSession(user_id=user_id, username=username, websocket=websocket)
    await manager.join_queue(subject=subject, count=count, player=player)

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            if msg.get("type") == "answer":
                await manager.handle_answer(user_id=user_id, chosen_index=int(msg.get("chosen_index", -1)))
    except WebSocketDisconnect:
        await manager.handle_disconnect(user_id)
    except Exception:
        await manager.handle_disconnect(user_id)

import random
from datetime import datetime, timedelta, timezone
from models import PasswordResetToken

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=6, max_length=128)

import json
import urllib.request

def send_reset_email(to_email: str, code: str):
    api_key = os.getenv("BREVO_API_KEY")
    if not api_key:
        print(f"[BREVO_MISSING_KEY] code={code} for {to_email}")
        return

    payload = {
        "sender": {"name": "StudyClash", "email": "studyclash9@gmail.com"},
        "to": [{"email": to_email}],
        "subject": "StudyClash - Password Reset Code",
        "htmlContent": (
            f"<div style='font-family:sans-serif;'>"
            f"<h2>StudyClash Password Reset</h2>"
            f"<p>Your 6-digit reset code is:</p>"
            f"<h1 style='letter-spacing:4px;'>{code}</h1>"
            f"<p>This code expires in 15 minutes.</p>"
            f"</div>"
        ),
    }
    req = urllib.request.Request(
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
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"[BREVO_OK] status={resp.status} to={to_email}")
    except Exception as e:
        print(f"[BREVO_ERROR] {e}")


@app.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="No account found with this email.")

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

    send_reset_email(user.email, code)
    return {"message": "If this email exists, a 6-digit reset code has been generated."}
@app.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or reset code")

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
        raise HTTPException(status_code=400, detail="Invalid or already used reset code")

    now = datetime.now(timezone.utc)
    expires = token_row.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < now:
        token_row.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="Reset code expired")

    user.password_hash = hash_password(payload.new_password)
    token_row.used = True
    db.commit()
    return {"message": "Password updated successfully"}


# ============================================================
# RevenueCat Webhook (Secure Payment Verification)
# ============================================================
import os
from datetime import datetime, timezone
from fastapi import Header, HTTPException, Request

REVENUECAT_WEBHOOK_SECRET = os.getenv("REVENUECAT_WEBHOOK_SECRET", "CHANGE_ME_TO_A_STRONG_SECRET")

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
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    # 1. Verify webhook secret (always enforced)
    if not REVENUECAT_WEBHOOK_SECRET or REVENUECAT_WEBHOOK_SECRET == "CHANGE_ME_TO_A_STRONG_SECRET":
        raise HTTPException(status_code=500, detail="Webhook secret not configured on server")
    expected = f"Bearer {REVENUECAT_WEBHOOK_SECRET}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    payload = await request.json()
    event = payload.get("event", {})
    event_type = event.get("type", "")
    app_user_id = event.get("app_user_id")
    product_id = event.get("product_id", "")
    transaction_id = event.get("transaction_id") or event.get("id")
    exp_ms = event.get("expiration_at_ms")

    if not app_user_id:
        return {"status": "ignored", "reason": "missing app_user_id"}

    try:
        user_id = int(app_user_id)
    except ValueError:
        return {"status": "ignored", "reason": "invalid user_id format"}

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return {"status": "ignored", "reason": "user not found"}

    # 2. Prevent duplicate crediting (Idempotency)
    if transaction_id:
        existing_tx = (
            db.query(models.DiamondTransaction)
            .filter(models.DiamondTransaction.reference_id == str(transaction_id))
            .first()
        )
        if existing_tx and event_type in ("INITIAL_PURCHASE", "RENEWAL", "NON_RENEWING_PURCHASE"):
            return {"status": "duplicate", "transaction_id": transaction_id}

    # 3. Handle diamond packs (one-time purchases)
    if event_type == "NON_RENEWING_PURCHASE" and product_id in DIAMOND_PACK_MAP:
        amount = DIAMOND_PACK_MAP[product_id]
        user.diamonds += amount
        db.add(
            models.DiamondTransaction(
                user_id=user.id,
                amount=amount,
                reason=f"iap_{product_id}",
                reference_id=str(transaction_id) if transaction_id else None,
            )
        )
        db.commit()
        return {"status": "ok", "credited_diamonds": amount, "new_balance": user.diamonds}

    # 4. Handle subscriptions
    if event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION"):
        user.is_premium = True
        if "annual" in product_id or "year" in product_id:
            user.subscription_plan = "annual"
            monthly_bonus = 250
        else:
            user.subscription_plan = "monthly"
            monthly_bonus = 250

        if exp_ms:
            user.subscription_expires_at = datetime.fromtimestamp(exp_ms / 1000, tz=timezone.utc)

        user.diamonds += monthly_bonus
        db.add(
            models.DiamondTransaction(
                user_id=user.id,
                amount=monthly_bonus,
                reason=f"sub_{user.subscription_plan}",
                reference_id=str(transaction_id) if transaction_id else None,
            )
        )
        db.commit()
        return {"status": "ok", "plan": user.subscription_plan, "new_balance": user.diamonds}

    if event_type in ("EXPIRATION", "REFUND"):
        user.is_premium = False
        user.subscription_plan = "free"
        db.commit()
        return {"status": "ok", "plan": "free"}

    return {"status": "ignored", "event_type": event_type}


