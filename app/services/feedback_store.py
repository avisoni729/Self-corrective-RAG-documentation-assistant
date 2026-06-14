import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.config import get_settings


def save_feedback(
    session_id: str,
    query_id: str,
    rating: str,
    comment: str | None = None,
) -> None:
    settings = get_settings()
    settings.feedback_file.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "query_id": query_id,
        "rating": rating,
        "comment": comment,
    }
    with settings.feedback_file.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
