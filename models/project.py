from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass(slots=True)
class Project:
    id: int | None
    name: str
    root_path: str
    language: str = "python"
    created_at: str | None = None
    updated_at: str | None = None

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
