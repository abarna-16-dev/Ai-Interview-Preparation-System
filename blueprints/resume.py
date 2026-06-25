from pathlib import Path

from docx import Document
from flask import Blueprint, jsonify, request
from flask_login import login_required

from ai_service import AIServiceError, extract_skills

resume_bp = Blueprint("resume", __name__)


def _read_pdf(file_storage):
    import fitz

    with fitz.open(stream=file_storage.read(), filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def _read_docx(file_storage):
    document = Document(file_storage)
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


@resume_bp.route("/resume/extract", methods=["POST"])
@login_required
def extract_resume():
    file_storage = request.files.get("file")
    text = request.form.get("paste_text", "").strip()

    if file_storage and file_storage.filename:
        suffix = Path(file_storage.filename.lower()).suffix
        if suffix == ".pdf":
            try:
                text = _read_pdf(file_storage)
            except ImportError:
                return jsonify({"error": "PDF parsing support is unavailable in this environment"}), 500
        elif suffix == ".docx":
            text = _read_docx(file_storage)
        elif suffix == ".txt":
            text = file_storage.read().decode("utf-8", errors="ignore")
        else:
            return jsonify({"error": "Unsupported file format"}), 400

    if not text:
        return jsonify({"skills": [], "message": "No skills detected because no resume text was provided."})

    try:
        skills = extract_skills(text)
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502

    if not skills:
        return jsonify({"skills": [], "message": "No skills detected from the resume."})
    return jsonify({"skills": skills})
