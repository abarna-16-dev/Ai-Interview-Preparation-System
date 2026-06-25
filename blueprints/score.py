from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from models import PracticeSession

score_bp = Blueprint("score", __name__)


@score_bp.route("/score/history")
@login_required
def history():
    sessions = (
        PracticeSession.query.filter_by(user_id=current_user.id)
        .order_by(PracticeSession.created_at.desc())
        .all()
    )
    payload = []
    for session in sessions:
        payload.append(
            {
                "id": session.id,
                "skills": session.skills.split(", ") if session.skills else [],
                "avg_score": session.avg_score,
                "created_at": session.created_at.isoformat() if session.created_at else None,
                "answers": [
                    {
                        "id": answer.id,
                        "question": answer.question,
                        "answer": answer.answer,
                        "score": answer.score,
                        "feedback": answer.feedback,
                        "q_type": answer.q_type,
                    }
                    for answer in session.answers
                ],
            }
        )
    return jsonify({"sessions": payload})
