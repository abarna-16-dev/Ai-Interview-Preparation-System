from datetime import datetime, timezone

from flask_login import UserMixin

from extensions import db, login_manager


def utc_now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    practice_sessions = db.relationship(
        "PracticeSession",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy=True,
    )


class PracticeSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    skills = db.Column(db.Text, nullable=False)
    avg_score = db.Column(db.Float, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    user = db.relationship("User", back_populates="practice_sessions")
    answers = db.relationship(
        "SessionAnswer",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy=True,
    )


class SessionAnswer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("practice_session.id"), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)
    score = db.Column(db.Float, nullable=False, default=0)
    feedback = db.Column(db.Text, nullable=False, default="")
    q_type = db.Column(db.String(20), nullable=False)

    session = db.relationship("PracticeSession", back_populates="answers")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
