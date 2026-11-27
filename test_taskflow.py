"""Automated verification suite for TaskFlow."""

from datetime import date, timedelta
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest

from app import TaskFlowApp
from models import DEFAULT_PRIORITY, Task
from storage import SettingsStorage, TaskStorage
from theme import DARK_COLORS, LIGHT_COLORS


class TestTaskFlow(unittest.TestCase):
    """Integration and persistence tests for TaskFlow."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.json_path = Path(self.temp_dir.name) / "tasks.json"
        self.settings_path = Path(self.temp_dir.name) / "settings.json"
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = TaskFlowApp(
            self.root,
            storage=TaskStorage(self.json_path),
            settings_storage=SettingsStorage(self.settings_path),
        )
        self.root.update()

    def _safe_destroy(self, root: tk.Tk) -> None:
        try:
            root.destroy()
        except tk.TclError:
            pass

    def tearDown(self) -> None:
        self._safe_destroy(self.root)
        self.temp_dir.cleanup()

    def _collect_labels(self, widget: tk.Misc) -> list[tk.Label]:
        labels: list[tk.Label] = []
        if isinstance(widget, tk.Label):
            labels.append(widget)
        for child in widget.winfo_children():
            labels.extend(self._collect_labels(child))
        return labels

    def _collect_label_texts(self, widget: tk.Misc) -> list[str]:
        texts: list[str] = []
        for label in self._collect_labels(widget):
            text = str(label.cget("text"))
            if text:
                texts.append(text)
        return texts

    def _find_buttons_by_text(self, widget: tk.Misc, text: str) -> list[tk.Button]:
        matches: list[tk.Button] = []
        if isinstance(widget, tk.Button) and str(widget.cget("text")) == text:
            matches.append(widget)
        for child in widget.winfo_children():
            matches.extend(self._find_buttons_by_text(child, text))
        return matches

    def test_empty_state_and_empty_title_validation(self) -> None:
        labels = self._collect_label_texts(self.app.tasks_container)
        self.assertIn("No tasks yet!", labels)
        self.assertEqual(self.app.priority_var.get(), DEFAULT_PRIORITY)

        self.app.title_entry.insert(0, "   ")
        self.app.add_button.invoke()
        self.root.update()

        self.assertEqual(self.app.get_counts(), (0, 0, 0))
        self.assertIn("Please enter a task title.", self.app.feedback_var.get())

    def test_priorities_create_badge_colors_and_edit(self) -> None:
        # 1. Create tasks with all three priority levels (Medium as default)
        self.app.title_entry.insert(0, "Medium default task")
        self.app.add_button.invoke()

        self.app.title_entry.insert(0, "High urgent task")
        self.app.priority_var.set("High")
        self.app.add_button.invoke()

        self.app.title_entry.insert(0, "Low optional task")
        self.app.priority_var.set("Low")
        self.app.add_button.invoke()
        self.root.update()

        # Priority dropdown resets to Medium after adding
        self.assertEqual(self.app.priority_var.get(), "Medium")

        priorities = {t.title: t.priority for t in self.app.tasks}
        self.assertEqual(priorities["Medium default task"], "Medium")
        self.assertEqual(priorities["High urgent task"], "High")
        self.assertEqual(priorities["Low optional task"], "Low")

        # Verify visually distinct badge colors (High=Red, Medium=Orange, Low=Green)
        badge_fg_by_text = {
            str(lbl.cget("text")): str(lbl.cget("fg"))
            for lbl in self._collect_labels(self.app.tasks_container)
        }
        self.assertEqual(
            badge_fg_by_text["Priority: High"], LIGHT_COLORS["priority_high"]
        )
        self.assertEqual(
            badge_fg_by_text["Priority: Medium"], LIGHT_COLORS["priority_medium"]
        )
        self.assertEqual(
            badge_fg_by_text["Priority: Low"], LIGHT_COLORS["priority_low"]
        )
        self.assertEqual(
            len(
                {
                    badge_fg_by_text["Priority: High"],
                    badge_fg_by_text["Priority: Medium"],
                    badge_fg_by_text["Priority: Low"],
                }
            ),
            3,
        )

        # 2. Edit an existing task's priority via the Edit dialog UI
        edit_buttons = self._find_buttons_by_text(self.app.tasks_container, "Edit")
        self.assertEqual(len(edit_buttons), 3)
        # First card is "Low optional task" (newest task inserted at index 0)
        edit_buttons[0].invoke()
        self.root.update()

        dialog = self.app._active_edit_dialog
        self.assertIsNotNone(dialog)
        # Update priority inside dialog and click Save Changes
        # Locate OptionMenu's StringVar or use update_task via Save flow
        option_menus = [
            w for w in dialog.winfo_children()[0].body.winfo_children()
            if isinstance(w, tk.OptionMenu)
        ]
        self.assertEqual(len(option_menus), 1)
        var_name = option_menus[0].cget("textvariable")
        dialog.setvar(var_name, "High")
        save_btns = self._find_buttons_by_text(dialog, "Save Changes")
        self.assertEqual(len(save_btns), 1)
        save_btns[0].invoke()
        self.root.update()

        self.assertEqual(self.app.tasks[0].priority, "High")

        # Also edit priority programmatically to Medium
        target_id = self.app.tasks[1].id
        self.assertTrue(self.app.update_task(target_id, priority="Low"))
        self.assertEqual(self.app.tasks[1].priority, "Low")

    def test_due_dates_and_overdue_detection(self) -> None:
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        # Invalid due date should fail cleanly without adding task
        self.app.title_entry.insert(0, "Bad date task")
        self.app.due_date_entry.insert(0, "2026-02-30")
        self.app.add_button.invoke()
        self.root.update()
        self.assertEqual(self.app.get_counts(), (0, 0, 0))
        self.assertIn("YYYY-MM-DD", self.app.feedback_var.get())

        # Clear invalid date and create tasks: no due date, future due date, past due date
        self.app.due_date_entry.delete(0, "end")
        self.app.add_button.invoke()  # "Bad date task" without due date

        self.app.title_entry.insert(0, "Upcoming task")
        self.app.due_date_entry.insert(0, tomorrow)
        self.app.add_button.invoke()

        self.app.title_entry.insert(0, "Late task")
        self.app.due_date_entry.insert(0, yesterday)
        self.app.add_button.invoke()
        self.root.update()

        self.assertEqual(self.app.get_counts(), (3, 3, 0))
        by_title = {t.title: t for t in self.app.tasks}
        self.assertIsNone(by_title["Bad date task"].due_date)
        self.assertEqual(by_title["Upcoming task"].due_date, tomorrow)
        self.assertEqual(by_title["Late task"].due_date, yesterday)

        self.assertFalse(by_title["Bad date task"].is_overdue())
        self.assertFalse(by_title["Upcoming task"].is_overdue())
        self.assertTrue(by_title["Late task"].is_overdue())

        labels = self._collect_label_texts(self.app.tasks_container)
        self.assertEqual(labels.count("Overdue"), 1)
        self.assertIn(f"Due: {yesterday}", labels)
        self.assertIn(f"Due: {tomorrow}", labels)

        # Completing an overdue task removes the Overdue label
        self.app.toggle_task(by_title["Late task"].id)
        self.root.update()
        self.assertFalse(by_title["Late task"].is_overdue())
        labels_after_complete = self._collect_label_texts(self.app.tasks_container)
        self.assertNotIn("Overdue", labels_after_complete)

        # Edit due date to clear it
        self.assertTrue(self.app.update_task(by_title["Upcoming task"].id, due_date=""))
        self.assertIsNone(by_title["Upcoming task"].due_date)

    def test_search_and_combined_status_filters(self) -> None:
        self.app.add_task("Prepare sprint slides", "Include Q4 metrics and roadmap")
        self.app.add_task("Review pull requests", "Check dark mode refactor")
        self.app.add_task("Buy groceries", "Milk, coffee, and sprint snacks")
        self.root.update()

        # Mark "Review pull requests" as completed
        review_task = next(t for t in self.app.tasks if t.title == "Review pull requests")
        self.app.toggle_task(review_task.id)

        # Live search by title (case-insensitive)
        self.app.search_entry.insert(0, "REVIEW")
        self.root.update()
        self.assertEqual(
            [t.title for t in self.app.get_visible_tasks()],
            ["Review pull requests"],
        )

        # Search by description across tasks ("sprint" is in title of 1 and description of 1)
        self.app.clear_search()
        self.app.search_entry.insert(0, "sprint")
        self.root.update()
        self.assertEqual(
            sorted(t.title for t in self.app.get_visible_tasks()),
            ["Buy groceries", "Prepare sprint slides"],
        )

        # Combine search with Pending & Completed filters
        self.app.clear_search()
        self.app.search_entry.insert(0, "refactor")
        self.app.set_filter("Pending")
        self.root.update()
        self.assertEqual(self.app.get_visible_tasks(), [])
        empty_labels = self._collect_label_texts(self.app.tasks_container)
        self.assertIn("No matching tasks found.", empty_labels)

        self.app.set_filter("Completed")
        self.root.update()
        self.assertEqual(
            [t.title for t in self.app.get_visible_tasks()],
            ["Review pull requests"],
        )

        # Clear search restores full Completed list
        self.app.clear_search_btn.invoke()
        self.root.update()
        self.assertEqual(self.app.search_var.get(), "")
        self.assertEqual(
            [t.title for t in self.app.get_visible_tasks()],
            ["Review pull requests"],
        )

    def test_theme_switching_and_restart_persistence(self) -> None:
        # Starts in light mode
        self.assertEqual(self.app.current_theme, "light")
        self.assertEqual(self.root.cget("bg"), LIGHT_COLORS["bg_app"])
        self.assertEqual(self.app.title_entry.cget("bg"), LIGHT_COLORS["bg_input"])
        self.assertEqual(self.app.theme_toggle_btn.cget("text"), "Dark Mode")

        # Toggle to dark mode via button
        self.app.theme_toggle_btn.invoke()
        self.root.update()

        self.assertEqual(self.app.current_theme, "dark")
        self.assertEqual(self.root.cget("bg"), DARK_COLORS["bg_app"])
        self.assertEqual(self.app.title_entry.cget("bg"), DARK_COLORS["bg_input"])
        self.assertEqual(self.app.title_entry.cget("fg"), DARK_COLORS["text_dark"])
        self.assertEqual(self.app.form_card.bg_inner, DARK_COLORS["bg_card"])
        self.assertEqual(self.app.theme_toggle_btn.cget("text"), "Light Mode")

        # Restart app and verify Dark Mode persists
        self.root.destroy()
        restarted_root = tk.Tk()
        restarted_root.withdraw()
        try:
            restarted_app = TaskFlowApp(
                restarted_root,
                storage=TaskStorage(self.json_path),
                settings_storage=SettingsStorage(self.settings_path),
            )
            restarted_root.update()
            self.assertEqual(restarted_app.current_theme, "dark")
            self.assertEqual(restarted_root.cget("bg"), DARK_COLORS["bg_app"])
            self.assertEqual(restarted_app.theme_toggle_btn.cget("text"), "Light Mode")

            # Switch back to Light Mode and verify
            restarted_app.theme_toggle_btn.invoke()
            restarted_root.update()
            self.assertEqual(restarted_app.current_theme, "light")
            self.assertEqual(restarted_root.cget("bg"), LIGHT_COLORS["bg_app"])
        finally:
            self._safe_destroy(restarted_root)

    def test_add_complete_filter_delete_and_restart_persistence(self) -> None:
        # 1. Add two tasks through the UI inputs and Add button
        self.app.title_entry.insert(0, "Prepare sprint slides")
        self.app.desc_text.insert("1.0", "Include Q4 metrics and roadmap")
        self.app.priority_var.set("High")
        self.app.due_date_entry.insert(0, "2026-12-15")
        self.app.add_button.invoke()

        self.app.title_entry.insert(0, "Review pull requests")
        self.app.desc_text.insert("1.0", "Check UI theme refactor")
        self.app.add_button.invoke()
        self.root.update()

        self.assertEqual(self.app.get_counts(), (2, 2, 0))
        self.assertEqual(self.app.total_var.get(), "2")
        self.assertEqual(self.app.pending_var.get(), "2")
        self.assertEqual(self.app.completed_var.get(), "0")

        # 2. Complete one task
        first_task_id = self.app.tasks[0].id
        second_task_id = self.app.tasks[1].id
        self.assertTrue(self.app.toggle_task(first_task_id))
        self.root.update()

        self.assertEqual(self.app.get_counts(), (2, 1, 1))

        # 3. Verify filtering: All, Pending, Completed
        self.app.set_filter("Pending")
        pending_titles = [t.title for t in self.app.get_visible_tasks()]
        self.assertEqual(pending_titles, ["Prepare sprint slides"])

        self.app.set_filter("Completed")
        completed_titles = [t.title for t in self.app.get_visible_tasks()]
        self.assertEqual(completed_titles, ["Review pull requests"])

        self.app.set_filter("All")
        self.assertEqual(len(self.app.get_visible_tasks()), 2)

        # 4. Restart application and verify task data persistence
        self.root.destroy()
        restarted_root = tk.Tk()
        restarted_root.withdraw()
        try:
            restarted_app = TaskFlowApp(
                restarted_root,
                storage=TaskStorage(self.json_path),
                settings_storage=SettingsStorage(self.settings_path),
            )
            restarted_root.update()

            self.assertEqual(restarted_app.get_counts(), (2, 1, 1))
            saved_titles = [t.title for t in restarted_app.tasks]
            self.assertEqual(
                saved_titles,
                ["Review pull requests", "Prepare sprint slides"],
            )
            self.assertTrue(restarted_app.tasks[0].completed)
            self.assertEqual(restarted_app.tasks[0].priority, "Medium")
            self.assertIsNone(restarted_app.tasks[0].due_date)

            self.assertFalse(restarted_app.tasks[1].completed)
            self.assertEqual(restarted_app.tasks[1].priority, "High")
            self.assertEqual(restarted_app.tasks[1].due_date, "2026-12-15")

            # 5. Delete pending task and check Pending empty-state message
            self.assertTrue(restarted_app.delete_task(second_task_id))
            restarted_app.set_filter("Pending")
            restarted_root.update()
            self.assertEqual(restarted_app.get_counts(), (1, 0, 1))
            pending_labels = self._collect_label_texts(restarted_app.tasks_container)
            self.assertIn("All caught up!", pending_labels)

            # Delete remaining task and verify All empty-state message
            self.assertTrue(restarted_app.delete_task(first_task_id))
            restarted_app.set_filter("All")
            restarted_root.update()
            self.assertEqual(restarted_app.get_counts(), (0, 0, 0))
            all_labels = self._collect_label_texts(restarted_app.tasks_container)
            self.assertIn("No tasks yet!", all_labels)
        finally:
            self._safe_destroy(restarted_root)

    def test_legacy_tasks_backward_compatibility(self) -> None:
        # Exact legacy format used by existing tasks.json (no priority or due_date)
        legacy_payload = [
            {
                "id": "0d4e6bd3cadd45c5b2dfa23710cbaa72",
                "title": "Complete group project",
                "description": "Finalize slides",
                "completed": False,
                "created_at": "2026-11-26T17:12:04.566766+00:00",
            },
            {
                "id": "1e886c1df1b446828a6b3b221dfbc700",
                "title": "Complete university assignment",
                "description": "",
                "completed": True,
                "created_at": "2026-11-26T17:06:08.135163+00:00",
            },
        ]
        self.json_path.write_text(json.dumps(legacy_payload), encoding="utf-8")

        legacy_root = tk.Tk()
        legacy_root.withdraw()
        try:
            legacy_app = TaskFlowApp(
                legacy_root,
                storage=TaskStorage(self.json_path),
                settings_storage=SettingsStorage(self.settings_path),
            )
            legacy_root.update()

            self.assertEqual(legacy_app.get_counts(), (2, 1, 1))
            t1, t2 = legacy_app.tasks
            self.assertEqual(t1.id, "0d4e6bd3cadd45c5b2dfa23710cbaa72")
            self.assertEqual(t1.description, "Finalize slides")
            self.assertFalse(t1.completed)
            self.assertEqual(t1.priority, "Medium")
            self.assertIsNone(t1.due_date)
            self.assertFalse(t1.is_overdue())

            self.assertEqual(t2.id, "1e886c1df1b446828a6b3b221dfbc700")
            self.assertTrue(t2.completed)
            self.assertEqual(t2.priority, "Medium")
            self.assertIsNone(t2.due_date)
        finally:
            self._safe_destroy(legacy_root)

    def test_corrupted_and_unexpected_json_resilience(self) -> None:
        # Invalid JSON syntax for tasks
        self.json_path.write_text("{not valid json", encoding="utf-8")
        tasks, warning = TaskStorage(self.json_path).load_tasks()
        self.assertEqual(tasks, [])
        self.assertIsNotNone(warning)

        # Unexpected top-level JSON object instead of list
        self.json_path.write_text(json.dumps({"wrong": "shape"}), encoding="utf-8")
        tasks, warning = TaskStorage(self.json_path).load_tasks()
        self.assertEqual(tasks, [])
        self.assertIsNotNone(warning)

        # Mix of valid and malformed task records
        mixed_payload = [
            {"title": "Valid task", "description": "Works fine", "completed": False},
            {"title": ""},
            "not-a-dict",
        ]
        self.json_path.write_text(json.dumps(mixed_payload), encoding="utf-8")
        tasks, warning = TaskStorage(self.json_path).load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].title, "Valid task")
        self.assertEqual(tasks[0].priority, "Medium")
        self.assertIsNone(tasks[0].due_date)
        self.assertIsNotNone(warning)

        # Corrupted settings JSON falls back to light mode
        self.settings_path.write_text("{broken", encoding="utf-8")
        self.assertEqual(SettingsStorage(self.settings_path).load_theme(), "light")

        # Invalid theme value in settings JSON falls back to light mode
        self.settings_path.write_text(json.dumps({"theme": "neon"}), encoding="utf-8")
        self.assertEqual(SettingsStorage(self.settings_path).load_theme(), "light")


if __name__ == "__main__":
    unittest.main(verbosity=2)
