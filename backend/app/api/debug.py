from fastapi import APIRouter

from app.services.groq import extract_interaction

router = APIRouter(prefix="/api/debug", tags=["debug"])


@router.post("/extract")
def debug_extract(payload: dict):
    # Accept either {"user_message": "..."} or raw {"message": "..."}
    user_message = payload.get("user_message") or payload.get("message") or payload.get("text")
    if not isinstance(user_message, str) or not user_message.strip():
        return {"error": "Missing user_message"}

    extracted = extract_interaction(user_message.strip())
    return extracted

