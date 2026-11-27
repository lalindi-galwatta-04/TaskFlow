"""Data model and validation helpers for TaskFlow."""

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any
import uuid

PRIORITY_LEVELS = ("High", "Medium", "Low")
DEFAULT_PRIORITY = "Medium"


def validate_title(title: str) -> str:
    """Validate and normalize a task title, raising ValueError if empty."""
    cleaned = title.strip()
    if not cleaned:
        raise ValueError("Please enter a task title.")
    return cleaned


def validate_priority(priority: str | None) -> str:
    """Validate and normalize a task priority level."""
    if priority is None:
        return DEFAULT_PRIORITY
    if not isinstance(priority, str):
        raise ValueError("Priority must be High, Medium, or Low.")
    cleaned = priority.strip().capitalize()
    if not cleaned:
        return DEFAULT_PRIORITY
    if cleaned not in PRIORITY_LEVELS:
        raise ValueError("Priority must be High, Medium, or Low.")
    return cleaned


def validate_due_date(due_date: str | None) -> str | None:
    """Validate an optional YYYY-MM-DD due date string, returning None if empty."""
    if due_date is None:
        return None
    if not isinstance(due_date, str):
        raise ValueError("Please enter a valid due date in YYYY-MM-DD format.")
    cleaned = due_date.strip()
    if not cleaned:
        return None
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(
            "Please enter a valid due date in YYYY-MM-DD format."
        ) from exc
    return parsed.isoformat()


@dataclass
class Task:
    """Represents a single to-do item."""

    title: str
    description: str = ""
    completed: bool = False
    priority: str = DEFAULT_PRIORITY
    due_date: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @classmethod
    def create(
        cls,
        title: str,
        description: str = "",
        priority: str | None = DEFAULT_PRIORITY,
        due_date: str | None = None,
    ) -> "Task":
        """Create a validated Task instance."""
        cleaned_title = validate_title(title)
        cleaned_description = description.strip()
        cleaned_priority = validate_priority(priority)
        cleaned_due_date = validate_due_date(due_date)
        return cls(
            title=cleaned_title,
            description=cleaned_description,
            priority=cleaned_priority,
            due_date=cleaned_due_date,
        )

    def is_overdue(self, today: date | None = None) -> bool:
        """Return True if the task is incomplete and past its due date."""
        if self.completed or not self.due_date:
            return False
        try:
            due = date.fromisoformat(self.due_date)
        except ValueError:
            return False
        reference_date = today if today is not None else date.today()
        return due < reference_date

    def to_dict(self) -> dict[str, Any]:
        """Serialize the task to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "completed": self.completed,
            "priority": self.priority,
            "due_date": self.due_date,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "Task":
        """Deserialize a task from a dictionary, raising ValueError if malformed."""
        if not isinstance(data, dict):
            raise ValueError("Task entry must be an object.")

        raw_title = data.get("title")
        if not isinstance(raw_title, str):
            raise ValueError("Task title must be a string.")
        cleaned_title = validate_title(raw_title)

        raw_description = data.get("description", "")
        description = raw_description.strip() if isinstance(raw_description, str) else ""

        raw_completed = data.get("completed", False)
        completed = bool(raw_completed)

        try:
            priority = validate_priority(data.get("priority"))
        except ValueError:
            priority = DEFAULT_PRIORITY

        try:
            due_date = validate_due_date(data.get("due_date"))
        except ValueError:
            due_date = None

        raw_id = data.get("id")
        task_id = raw_id if isinstance(raw_id, str) and raw_id.strip() else uuid.uuid4().hex

        raw_created = data.get("created_at")
        created_at = (
            raw_created
            if isinstance(raw_created, str) and raw_created.strip()
            else datetime.now(timezone.utc).isoformat()
        )

        return cls(
            id=task_id,
            title=cleaned_title,
            description=description,
            completed=completed,
            priority=priority,
            due_date=due_date,
            created_at=created_at,
        )
