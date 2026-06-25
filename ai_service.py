import json
import os
from typing import Any

import requests


class AIServiceError(Exception):
    def __init__(self, message: str, status_code: int | None = None, body: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "meta-llama/llama-3.1-8b-instruct"


def _call_openrouter(prompt: str) -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise AIServiceError("OPENROUTER_API_KEY is not configured", status_code=500)

    response = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "AI Interview Prep",
        },
        json={
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 2048,
        },
        timeout=60,
    )

    if not response.ok:
        raise AIServiceError(
            "OpenRouter request failed",
            status_code=response.status_code,
            body=response.text,
        )

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIServiceError("Malformed OpenRouter response", body=data) from exc


def _extract_json(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    return json.loads(text)


def _extract_json_array(text: str):
    """Parse a JSON array from text, salvaging truncated responses."""
    text = text.strip()
    # Strip markdown code fences if present
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            stripped = part.strip()
            if stripped.startswith("[") or stripped.startswith("json"):
                text = stripped.lstrip("json").strip()
                break

    start = text.find("[")
    if start == -1:
        raise ValueError("No JSON array found in response")

    text = text[start:]
    end = text.rfind("]")

    if end != -1:
        # Normal case: complete array
        try:
            return json.loads(text[: end + 1])
        except json.JSONDecodeError:
            pass

    # Truncated array — attempt to salvage complete objects
    # Find all complete {...} objects before the truncation point
    salvaged = []
    depth = 0
    obj_start = None
    in_string = False
    escape_next = False
    for i, ch in enumerate(text):
        if escape_next:
            escape_next = False
            continue
        if ch == "\\" and in_string:
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            if depth == 0:
                obj_start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and obj_start is not None:
                try:
                    obj = json.loads(text[obj_start: i + 1])
                    salvaged.append(obj)
                except json.JSONDecodeError:
                    pass
                obj_start = None

    if salvaged:
        return salvaged

    raise ValueError("Could not parse any valid JSON objects from response")


def generate_questions(skills):
    prompt = (
        "Generate exactly 5 technical and 3 HR interview questions for the following skills.\n"
        f"Skills: {skills}\n"
        'Return valid JSON in this format: {"technical": ["..."], "hr": ["..."]}.'
    )
    content = _call_openrouter(prompt)
    data = _extract_json(content)
    return {
        "technical": list(data.get("technical", []))[:5],
        "hr": list(data.get("hr", []))[:3],
    }


def extract_skills(resume_text):
    prompt = (
        "Extract the most relevant technical and professional skill keywords from this resume text.\n"
        "Return only a JSON array of short keyword strings.\n"
        f"Resume text:\n{resume_text}"
    )
    content = _call_openrouter(prompt)
    skills = _extract_json_array(content)
    return [str(skill).strip() for skill in skills if str(skill).strip()]


def evaluate_answer(question, answer, q_type):
    prompt = (
        "Evaluate the interview answer.\n"
        f"Question type: {q_type}\n"
        f"Question: {question}\n"
        f"Answer: {answer}\n"
        'Return valid JSON with keys "score" (integer 0 to 10) and "feedback" (string).'
    )
    content = _call_openrouter(prompt)
    data = _extract_json(content)
    score = int(data.get("score", 0))
    score = max(0, min(10, score))
    return {"score": score, "feedback": str(data.get("feedback", "")).strip()}


def _safe_evaluate_single(ans: dict) -> dict:
    """Evaluate a single answer; returns score=0 with an error note on failure."""
    try:
        result = evaluate_answer(
            ans.get("question", ""),
            ans.get("answer", ""),
            ans.get("q_type", "technical"),
        )
        return {
            "question": ans.get("question", ""),
            "answer": ans.get("answer", ""),
            "q_type": ans.get("q_type", "technical"),
            "score": result["score"],
            "feedback": result["feedback"],
        }
    except Exception:
        return {
            "question": ans.get("question", ""),
            "answer": ans.get("answer", ""),
            "q_type": ans.get("q_type", "technical"),
            "score": 0,
            "feedback": "Evaluation could not be completed for this answer.",
        }


def evaluate_all_answers(answers):
    """Evaluate all answers in a single batch call.

    Falls back to per-answer evaluation if the batch call fails or returns
    an incomplete result, so scores are never silently left at 0.
    """
    if not answers:
        return []

    # --- Attempt batch evaluation ---
    prompt_lines = [
        "Evaluate the following interview answers in order.",
        "For each answer provide an integer score 0-10 and brief feedback (max 2 sentences).",
        'Return ONLY a valid JSON array like: [{"score": 7, "feedback": "..."}]',
        "No explanation before or after the JSON. Array length must equal the number of answers.",
        "",
        "Answers to evaluate:",
    ]
    for idx, ans in enumerate(answers):
        prompt_lines.append(
            f"[{idx + 1}] ({ans.get('q_type', 'technical')}) "
            f"Q: {ans.get('question', '')} "
            f"A: {ans.get('answer', '')}"
        )
    prompt = "\n".join(prompt_lines)

    batch_results = None
    try:
        content = _call_openrouter(prompt)
        parsed = _extract_json_array(content)
        if isinstance(parsed, list) and len(parsed) == len(answers):
            batch_results = parsed
    except Exception:
        pass  # Fall through to per-answer evaluation

    if batch_results is not None:
        evaluated = []
        for idx, ans in enumerate(answers):
            res = batch_results[idx] if idx < len(batch_results) else {}
            score = 0
            feedback = "No feedback generated."
            if isinstance(res, dict):
                try:
                    score = max(0, min(10, int(res.get("score", 0))))
                except (ValueError, TypeError):
                    score = 0
                feedback = str(res.get("feedback", "No feedback generated.")).strip()
            evaluated.append({
                "question": ans.get("question", ""),
                "answer": ans.get("answer", ""),
                "q_type": ans.get("q_type", "technical"),
                "score": score,
                "feedback": feedback,
            })
        return evaluated

    # --- Fallback: evaluate each answer individually ---
    return [_safe_evaluate_single(ans) for ans in answers]

