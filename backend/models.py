from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime,
    ForeignKey, JSON, func
)
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    diamonds = Column(Integer, default=30, nullable=False)
    is_premium = Column(Boolean, default=False, nullable=False)
    subscription_plan = Column(String(20), default="free", nullable=False)
    subscription_expires_at = Column(DateTime(timezone=True), nullable=True)

    human_rating = Column(Integer, default=1000, nullable=False)
    ai_rating = Column(Integer, default=1000, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(50), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)
    correct_index = Column(Integer, nullable=False)
    difficulty = Column(String(20), default="medium", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    session_key = Column(String(64), unique=True, nullable=True, index=True)

    subject = Column(String(50), nullable=False, index=True)
    mode = Column(String(10), nullable=False, index=True)
    question_count = Column(Integer, nullable=False)

    player1_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    player2_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    player1_score = Column(Integer, default=0, nullable=False)
    player2_score = Column(Integer, default=0, nullable=False)

    winner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(20), default="playing", nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class DiamondTransaction(Base):
    __tablename__ = "diamond_transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)
    reason = Column(String(50), nullable=False)
    reference_id = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    code = Column(String(6), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
