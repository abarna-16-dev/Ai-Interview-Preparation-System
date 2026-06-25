from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from ai_service import AIServiceError, evaluate_answer, evaluate_all_answers
from extensions import db
from models import PracticeSession, SessionAnswer

practice_bp = Blueprint("practice", __name__)


@practice_bp.route("/practice/evaluate", methods=["POST"])
@login_required
def evaluate():
    payload = request.get_json(silent=True) or {}
    try:
        result = evaluate_answer(
            payload.get("question", ""),
            payload.get("answer", ""),
            payload.get("q_type", "technical"),
        )
        return jsonify(result)
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502


@practice_bp.route("/practice/save", methods=["POST"])
@login_required
def save():
    payload = request.get_json(silent=True) or {}
    skills = payload.get("skills", [])
    answers = payload.get("answers", [])

    try:
        evaluated_answers = evaluate_all_answers(answers)
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502

    session = PracticeSession(
        user_id=current_user.id,
        skills=", ".join(skills) if isinstance(skills, list) else str(skills),
        avg_score=0,
    )
    db.session.add(session)
    db.session.flush()

    total = 0
    count = 0
    for answer in evaluated_answers:
        score = float(answer.get("score", 0))
        total += score
        count += 1
        db.session.add(
            SessionAnswer(
                session_id=session.id,
                question=answer.get("question", ""),
                answer=answer.get("answer", ""),
                score=score,
                feedback=answer.get("feedback", ""),
                q_type=answer.get("q_type", "technical"),
            )
        )

    session.avg_score = round(total / count, 2) if count else 0
    db.session.commit()
    return jsonify({"session_id": session.id, "avg_score": session.avg_score})

