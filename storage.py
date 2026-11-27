"""JSON persistence layer for TaskFlow tasks and theme settings."""

import json
import os
from pathlib import Path

from models import Task

DEFAULT_STORAGE_PATH = Path(__file__).resolve().parent / "tasks.json"
DEFAULT_SETTINGS_PATH = Path(__file__).resolve().parent / "settings.json"
VALID_THEMES = ("light", "dark")
DEFAULT_THEME = "light"


class TaskStorage:
    """Handles safe loading and saving of tasks in a local JSON file."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        self.file_path = Path(file_path) if file_path is not None else DEFAULT_STORAGE_PATH

    def load_tasks(self) -> tuple[list[Task], str | None]:
        """Load tasks from JSON, returning (tasks, optional_warning)."""
        if not self.file_path.exists():
            return [], None

        try:
            content = self.file_path.read_text(encoding="utf-8")
        except OSError as exc:
            return [], f"Unable to read saved tasks ({exc}). Starting with an empty list."

        if not content.strip():
            return [], None

        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            return [], "Saved tasks file contains invalid JSON. Starting with an empty list."

        if not isinstance(payload, list):
            return [], "Saved tasks file has an unexpected format. Starting with an empty list."

        tasks: list[Task] = []
        skipped = 0
        for item in payload:
            try:
                tasks.append(Task.from_dict(item))
            except ValueError:
                skipped += 1

        warning = (
            f"Skipped {skipped} malformed task record(s) while loading."
            if skipped > 0
            else None
        )
        return tasks, warning

    def save_tasks(self, tasks: list[Task]) -> str | None:
        """Persist tasks to JSON atomically, returning an error message on failure."""
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            serialized = json.dumps(
                [task.to_dict() for task in tasks],
                indent=2,
                ensure_ascii=False,
            )
            temp_path = self.file_path.with_suffix(".json.tmp")
            temp_path.write_text(serialized, encoding="utf-8")
            os.replace(temp_path, self.file_path)
            return None
        except (OSError, TypeError) as exc:
            return f"Could not save tasks: {exc}"


class SettingsStorage:
    """Handles safe loading and saving of application preferences (e.g., theme)."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        self.file_path = (
            Path(file_path) if file_path is not None else DEFAULT_SETTINGS_PATH
        )

    def load_theme(self) -> str:
        """Load the saved theme name, falling back safely to light mode."""
        if not self.file_path.exists():
            return DEFAULT_THEME

        try:
            content = self.file_path.read_text(encoding="utf-8")
        except OSError:
            return DEFAULT_THEME

        if not content.strip():
            return DEFAULT_THEME

        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            return DEFAULT_THEME

        if not isinstance(payload, dict):
            return DEFAULT_THEME

        theme = payload.get("theme")
        if isinstance(theme, str) and theme in VALID_THEMES:
            return theme
        return DEFAULT_THEME

    def save_theme(self, theme: str) -> str | None:
        """Persist the selected theme atomically, returning an error on failure."""
        normalized = theme if theme in VALID_THEMES else DEFAULT_THEME
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            serialized = json.dumps(
                {"theme": normalized},
                indent=2,
                ensure_ascii=False,
            )
            temp_path = self.file_path.with_suffix(".json.tmp")
            temp_path.write_text(serialized, encoding="utf-8")
            os.replace(temp_path, self.file_path)
            return None
        except (OSError, TypeError) as exc:
            return f"Could not save settings: {exc}"
