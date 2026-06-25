from flask import Blueprint, jsonify, render_template, request
from flask_login import login_required

from ai_service import AIServiceError, generate_questions

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def home():
    return render_template("dashboard/index.html")


@main_bp.route("/generate", methods=["POST"])
@login_required
def generate():
    payload = request.get_json(silent=True) or {}
    skills = payload.get("skills", [])
    try:
        questions = generate_questions(skills)
        return jsonify(questions)
    except AIServiceError as exc:
        return jsonify({"error": str(exc), "status_code": exc.status_code}), 502
