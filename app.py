"""Main Tkinter user interface for the TaskFlow To-Do application."""

import tkinter as tk
from tkinter import ttk
from typing import Any

from models import (
    DEFAULT_PRIORITY,
    PRIORITY_LEVELS,
    Task,
    validate_due_date,
    validate_priority,
    validate_title,
)
from storage import SettingsStorage, TaskStorage
from theme import FONTS, RoundedCard, get_palette

FILTER_OPTIONS = ("All", "Pending", "Completed")
_UNSET = object()


class TaskFlowApp:
    """Modern To-Do list desktop application with Light and Dark themes."""

    def __init__(
        self,
        root: tk.Tk,
        storage: TaskStorage | None = None,
        settings_storage: SettingsStorage | None = None,
    ) -> None:
        self.root = root
        self.storage = storage or TaskStorage()
        if settings_storage is not None:
            self.settings_storage = settings_storage
        elif storage is not None:
            self.settings_storage = SettingsStorage(
                self.storage.file_path.parent / "settings.json"
            )
        else:
            self.settings_storage = SettingsStorage()

        self.tasks: list[Task] = []
        self.current_filter: str = "All"
        self.current_theme: str = self.settings_storage.load_theme()
        self.colors: dict[str, str] = get_palette(self.current_theme)

        self.total_var = tk.StringVar(value="0")
        self.pending_var = tk.StringVar(value="0")
        self.completed_var = tk.StringVar(value="0")
        self.feedback_var = tk.StringVar(value="")
        self.priority_var = tk.StringVar(value=DEFAULT_PRIORITY)
        self.search_var = tk.StringVar(value="")

        self._feedback_is_error: bool = True
        self._filter_buttons: dict[str, tk.Button] = {}
        self._task_card_widgets: list[tk.Widget] = []
        self._stat_cards: list[tuple[RoundedCard, tk.Label, tk.Label, str]] = []
        self._active_edit_dialog: tk.Toplevel | None = None

        self._style = ttk.Style(self.root)
        try:
            self._style.theme_use("clam")
        except tk.TclError:
            pass

        self._configure_window()
        self._build_layout()
        self.search_var.trace_add("write", lambda *_args: self._on_search_change())
        self._apply_theme()
        self._load_initial_tasks()

    def _configure_window(self) -> None:
        """Set main window metadata, sizing, and initial background."""
        self.root.title("TaskFlow — Modern To-Do List")
        self.root.geometry("780x820")
        self.root.minsize(600, 620)
        self.root.configure(bg=self.colors["bg_app"])

    def _build_layout(self) -> None:
        """Assemble all application sections."""
        self.container = tk.Frame(self.root, bg=self.colors["bg_app"])
        self.container.pack(fill="both", expand=True, padx=24, pady=18)

        self._build_header(self.container)
        self._build_stats_bar(self.container)
        self._build_add_task_card(self.container)
        self._build_search_bar(self.container)
        self._build_filter_bar(self.container)
        self._build_task_list_area(self.container)

    def _build_header(self, parent: tk.Frame) -> None:
        """Build the application title, tagline, and theme toggle button."""
        self.header_frame = tk.Frame(parent, bg=self.colors["bg_app"])
        self.header_frame.pack(fill="x", pady=(0, 12))

        self.title_row = tk.Frame(self.header_frame, bg=self.colors["bg_app"])
        self.title_row.pack(fill="x")

        self.brand_label = tk.Label(
            self.title_row,
            text="TaskFlow",
            font=FONTS["brand"],
            fg=self.colors["text_dark"],
            bg=self.colors["bg_app"],
        )
        self.brand_label.pack(side="left")

        self.tagline_label = tk.Label(
            self.title_row,
            text="  Organize  •  Focus  •  Finish  ",
            font=FONTS["badge"],
            fg=self.colors["primary_text"],
            bg=self.colors["bg_pill"],
            padx=8,
            pady=4,
        )
        self.tagline_label.pack(side="left", padx=(12, 0), pady=(4, 0))

        self.theme_toggle_btn = tk.Button(
            self.title_row,
            text="",
            font=FONTS["small_button"],
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5,
            bd=0,
            command=self.toggle_theme,
        )
        self.theme_toggle_btn.pack(side="right", pady=(4, 0))

        self.subtitle_label = tk.Label(
            self.header_frame,
            text="Keep your daily priorities clear, scheduled, and saved automatically.",
            font=FONTS["subtitle"],
            fg=self.colors["text_muted"],
            bg=self.colors["bg_app"],
        )
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

    def _build_stats_bar(self, parent: tk.Frame) -> None:
        """Build the three summary metric cards (Total, Pending, Completed)."""
        self.stats_frame = tk.Frame(parent, bg=self.colors["bg_app"])
        self.stats_frame.pack(fill="x", pady=(0, 12))

        specs = [
            ("TOTAL TASKS", self.total_var, "text_dark"),
            ("PENDING", self.pending_var, "primary"),
            ("COMPLETED", self.completed_var, "success"),
        ]

        for idx, (label_text, var, color_key) in enumerate(specs):
            card = RoundedCard(
                self.stats_frame,
                bg_outer=self.colors["bg_app"],
                bg_inner=self.colors["bg_card"],
                border_color=self.colors["border"],
                radius=12,
                pad_x=14,
                pad_y=10,
            )
            pad_right = 10 if idx < len(specs) - 1 else 0
            card.pack(side="left", fill="x", expand=True, padx=(0, pad_right))

            title_lbl = tk.Label(
                card.body,
                text=label_text,
                font=FONTS["stat_label"],
                fg=self.colors["text_muted"],
                bg=self.colors["bg_card"],
            )
            title_lbl.pack(anchor="w")

            value_lbl = tk.Label(
                card.body,
                textvariable=var,
                font=FONTS["stat_value"],
                fg=self.colors[color_key],
                bg=self.colors["bg_card"],
            )
            value_lbl.pack(anchor="w", pady=(2, 0))
            self._stat_cards.append((card, title_lbl, value_lbl, color_key))

    def _build_add_task_card(self, parent: tk.Frame) -> None:
        """Build the rounded form card for creating a new task."""
        self.form_card = RoundedCard(
            parent,
            bg_outer=self.colors["bg_app"],
            bg_inner=self.colors["bg_card"],
            border_color=self.colors["border"],
            radius=14,
            pad_x=16,
            pad_y=12,
        )
        self.form_card.pack(fill="x", pady=(0, 12))

        self.form_heading_label = tk.Label(
            self.form_card.body,
            text="Add a New Task",
            font=FONTS["section"],
            fg=self.colors["text_dark"],
            bg=self.colors["bg_card"],
        )
        self.form_heading_label.pack(anchor="w", pady=(0, 8))

        self.title_field_label = tk.Label(
            self.form_card.body,
            text="Title *",
            font=FONTS["badge"],
            fg=self.colors["text_muted"],
            bg=self.colors["bg_card"],
        )
        self.title_field_label.pack(anchor="w")

        self.title_entry = tk.Entry(
            self.form_card.body,
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
        )
        self.title_entry.pack(fill="x", ipady=6, pady=(3, 8))
        self.title_entry.bind("<Return>", lambda _e: self.add_task())

        self.desc_field_label = tk.Label(
            self.form_card.body,
            text="Description (optional)",
            font=FONTS["badge"],
            fg=self.colors["text_muted"],
            bg=self.colors["bg_card"],
        )
        self.desc_field_label.pack(anchor="w")

        self.desc_text = tk.Text(
            self.form_card.body,
            height=2,
            font=FONTS["input"],
            relief="flat",
            wrap="word",
            highlightthickness=1,
            padx=6,
            pady=5,
        )
        self.desc_text.pack(fill="x", pady=(3, 8))

        self.meta_row = tk.Frame(self.form_card.body, bg=self.colors["bg_card"])
        self.meta_row.pack(fill="x", pady=(0, 10))

        self.priority_col = tk.Frame(self.meta_row, bg=self.colors["bg_card"])
        self.priority_col.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.priority_field_label = tk.Label(
            self.priority_col,
            text="Priority",
            font=FONTS["badge"],
            fg=self.colors["text_muted"],
            bg=self.colors["bg_card"],
        )
        self.priority_field_label.pack(anchor="w")

        self.priority_menu = tk.OptionMenu(
            self.priority_col,
            self.priority_var,
            *PRIORITY_LEVELS,
        )
        self.priority_menu.configure(
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
            bd=0,
            anchor="w",
            cursor="hand2",
            padx=10,
            pady=4,
        )
        self.priority_menu.pack(fill="x", pady=(3, 0))

        self.due_col = tk.Frame(self.meta_row, bg=self.colors["bg_card"])
        self.due_col.pack(side="left", fill="x", expand=True)

        self.due_field_label = tk.Label(
            self.due_col,
            text="Due Date (YYYY-MM-DD, optional)",
            font=FONTS["badge"],
            fg=self.colors["text_muted"],
            bg=self.colors["bg_card"],
        )
        self.due_field_label.pack(anchor="w")

        self.due_date_entry = tk.Entry(
            self.due_col,
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
        )
        self.due_date_entry.pack(fill="x", ipady=5, pady=(3, 0))
        self.due_date_entry.bind("<Return>", lambda _e: self.add_task())

        self.action_row = tk.Frame(self.form_card.body, bg=self.colors["bg_card"])
        self.action_row.pack(fill="x")

        self.feedback_label = tk.Label(
            self.action_row,
            textvariable=self.feedback_var,
            font=FONTS["subtitle"],
            fg=self.colors["danger"],
            bg=self.colors["bg_card"],
            anchor="w",
        )
        self.feedback_label.pack(side="left", fill="x", expand=True)

        self.add_button = tk.Button(
            self.action_row,
            text="+ Add Task",
            font=FONTS["button"],
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=7,
            bd=0,
            command=self.add_task,
        )
        self.add_button.pack(side="right")

    def _build_search_bar(self, parent: tk.Frame) -> None:
        """Build the live search bar with clear-search button."""
        self.search_card = RoundedCard(
            parent,
            bg_outer=self.colors["bg_app"],
            bg_inner=self.colors["bg_card"],
            border_color=self.colors["border"],
            radius=12,
            pad_x=12,
            pad_y=8,
        )
        self.search_card.pack(fill="x", pady=(0, 10))

        self.search_row = tk.Frame(self.search_card.body, bg=self.colors["bg_card"])
        self.search_row.pack(fill="x")

        self.search_label = tk.Label(
            self.search_row,
            text="Search",
            font=FONTS["small_button"],
            fg=self.colors["primary_text"],
            bg=self.colors["bg_card"],
        )
        self.search_label.pack(side="left", padx=(0, 8))

        self.search_entry = tk.Entry(
            self.search_row,
            textvariable=self.search_var,
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
        )
        self.search_entry.pack(side="left", fill="x", expand=True, ipady=5)

        self.clear_search_btn = tk.Button(
            self.search_row,
            text="Clear",
            font=FONTS["small_button"],
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=4,
            bd=0,
            state="disabled",
            command=self.clear_search,
        )
        self.clear_search_btn.pack(side="right", padx=(8, 0))

    def _build_filter_bar(self, parent: tk.Frame) -> None:
        """Build the All / Pending / Completed filter controls."""
        self.filter_bar = tk.Frame(parent, bg=self.colors["bg_app"])
        self.filter_bar.pack(fill="x", pady=(0, 10))

        self.tasks_heading_label = tk.Label(
            self.filter_bar,
            text="Tasks",
            font=FONTS["section"],
            fg=self.colors["text_dark"],
            bg=self.colors["bg_app"],
        )
        self.tasks_heading_label.pack(side="left")

        self.pill_group = tk.Frame(self.filter_bar, bg=self.colors["bg_app"])
        self.pill_group.pack(side="right")

        for option in FILTER_OPTIONS:
            btn = tk.Button(
                self.pill_group,
                text=option,
                font=FONTS["small_button"],
                relief="flat",
                cursor="hand2",
                padx=14,
                pady=5,
                bd=0,
                command=lambda opt=option: self.set_filter(opt),
            )
            btn.pack(side="left", padx=(6, 0))
            self._filter_buttons[option] = btn

    def _build_task_list_area(self, parent: tk.Frame) -> None:
        """Build the scrollable container that holds rounded task cards."""
        self.list_wrapper = tk.Frame(parent, bg=self.colors["bg_app"])
        self.list_wrapper.pack(fill="both", expand=True)

        self.list_canvas = tk.Canvas(
            self.list_wrapper,
            bg=self.colors["bg_app"],
            highlightthickness=0,
            bd=0,
        )
        self.list_scrollbar = ttk.Scrollbar(
            self.list_wrapper,
            orient="vertical",
            command=self.list_canvas.yview,
            style="TaskFlow.Vertical.TScrollbar",
        )
        self.list_canvas.configure(yscrollcommand=self.list_scrollbar.set)

        self.list_scrollbar.pack(side="right", fill="y")
        self.list_canvas.pack(side="left", fill="both", expand=True)

        self.tasks_container = tk.Frame(self.list_canvas, bg=self.colors["bg_app"])
        self._list_window_id = self.list_canvas.create_window(
            (0, 0),
            window=self.tasks_container,
            anchor="nw",
        )

        self.tasks_container.bind(
            "<Configure>",
            lambda _e: self.list_canvas.configure(
                scrollregion=self.list_canvas.bbox("all")
            ),
        )
        self.list_canvas.bind(
            "<Configure>",
            lambda event: self.list_canvas.itemconfigure(
                self._list_window_id,
                width=event.width,
            ),
        )
        self.list_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event: tk.Event) -> None:
        """Scroll the task list vertically when using the mouse wheel."""
        try:
            if self.list_canvas.winfo_exists():
                self.list_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except tk.TclError:
            pass

    def _load_initial_tasks(self) -> None:
        """Load persisted tasks on startup and show a non-fatal warning if needed."""
        loaded_tasks, warning = self.storage.load_tasks()
        self.tasks = loaded_tasks
        if warning:
            self._show_feedback(warning, is_error=True)
        self._refresh_ui()

    def _show_feedback(self, message: str, is_error: bool = True) -> None:
        """Display inline status or validation feedback."""
        self._feedback_is_error = is_error
        self.feedback_label.configure(
            fg=self.colors["danger"] if is_error else self.colors["success"]
        )
        self.feedback_var.set(message)

    def _clear_feedback(self) -> None:
        """Clear any active inline feedback message."""
        self.feedback_var.set("")

    def _style_entry_widget(self, widget: tk.Entry | tk.Text) -> None:
        """Apply theme colors to an Entry or Text input widget."""
        widget.configure(
            bg=self.colors["bg_input"],
            fg=self.colors["text_dark"],
            insertbackground=self.colors["primary"],
            highlightbackground=self.colors["border"],
            highlightcolor=self.colors["primary"],
        )

    def _style_option_menu(self, menu_btn: tk.OptionMenu) -> None:
        """Apply theme colors to an OptionMenu and its dropdown menu."""
        menu_btn.configure(
            bg=self.colors["bg_input"],
            fg=self.colors["text_dark"],
            activebackground=self.colors["bg_pill"],
            activeforeground=self.colors["text_dark"],
            highlightbackground=self.colors["border"],
            highlightcolor=self.colors["primary"],
        )
        dropdown = menu_btn["menu"]
        dropdown.configure(
            bg=self.colors["bg_card"],
            fg=self.colors["text_dark"],
            activebackground=self.colors["primary"],
            activeforeground="#FFFFFF",
            bd=0,
        )

    def _style_filter_buttons(self) -> None:
        """Highlight the active filter button using the current theme."""
        for option, btn in self._filter_buttons.items():
            is_active = option == self.current_filter
            btn.configure(
                bg=self.colors["primary"] if is_active else self.colors["bg_card"],
                fg="#FFFFFF" if is_active else self.colors["primary_text"],
                activebackground=(
                    self.colors["primary_hover"]
                    if is_active
                    else self.colors["bg_pill"]
                ),
                activeforeground="#FFFFFF" if is_active else self.colors["primary_text"],
            )

    def _style_clear_search_button(self) -> None:
        """Update clear-search button state and appearance."""
        has_query = bool(self.search_var.get())
        self.clear_search_btn.configure(
            state="normal" if has_query else "disabled",
            bg=self.colors["secondary_btn_bg"] if has_query else self.colors["bg_input"],
            fg=self.colors["secondary_btn_fg"] if has_query else self.colors["text_muted"],
            activebackground=self.colors["secondary_btn_hover"],
            activeforeground=self.colors["secondary_btn_fg"],
            disabledforeground=self.colors["text_muted"],
        )

    def _apply_theme(self) -> None:
        """Apply the active Light or Dark theme palette to all UI elements."""
        c = self.colors
        self.root.configure(bg=c["bg_app"])
        self.container.configure(bg=c["bg_app"])

        # Header
        self.header_frame.configure(bg=c["bg_app"])
        self.title_row.configure(bg=c["bg_app"])
        self.brand_label.configure(bg=c["bg_app"], fg=c["text_dark"])
        self.tagline_label.configure(bg=c["bg_pill"], fg=c["primary_text"])
        self.subtitle_label.configure(bg=c["bg_app"], fg=c["text_muted"])

        toggle_text = "Dark Mode" if self.current_theme == "light" else "Light Mode"
        self.theme_toggle_btn.configure(
            text=toggle_text,
            bg=c["secondary_btn_bg"],
            fg=c["secondary_btn_fg"],
            activebackground=c["secondary_btn_hover"],
            activeforeground=c["secondary_btn_fg"],
        )

        # Stats bar
        self.stats_frame.configure(bg=c["bg_app"])
        for card, title_lbl, value_lbl, color_key in self._stat_cards:
            card.set_colors(c["bg_app"], c["bg_card"], c["border"])
            title_lbl.configure(bg=c["bg_card"], fg=c["text_muted"])
            value_lbl.configure(bg=c["bg_card"], fg=c[color_key])

        # Add task card
        self.form_card.set_colors(c["bg_app"], c["bg_card"], c["border"])
        for lbl in (
            self.form_heading_label,
            self.title_field_label,
            self.desc_field_label,
            self.priority_field_label,
            self.due_field_label,
        ):
            lbl.configure(bg=c["bg_card"])
        self.form_heading_label.configure(fg=c["text_dark"])
        for field_lbl in (
            self.title_field_label,
            self.desc_field_label,
            self.priority_field_label,
            self.due_field_label,
        ):
            field_lbl.configure(fg=c["text_muted"])

        for frame in (self.meta_row, self.priority_col, self.due_col, self.action_row):
            frame.configure(bg=c["bg_card"])

        self._style_entry_widget(self.title_entry)
        self._style_entry_widget(self.desc_text)
        self._style_entry_widget(self.due_date_entry)
        self._style_option_menu(self.priority_menu)

        self.feedback_label.configure(
            bg=c["bg_card"],
            fg=c["danger"] if self._feedback_is_error else c["success"],
        )
        self.add_button.configure(
            bg=c["primary"],
            fg="#FFFFFF",
            activebackground=c["primary_hover"],
            activeforeground="#FFFFFF",
        )

        # Search bar
        self.search_card.set_colors(c["bg_app"], c["bg_card"], c["border"])
        self.search_row.configure(bg=c["bg_card"])
        self.search_label.configure(bg=c["bg_card"], fg=c["primary_text"])
        self._style_entry_widget(self.search_entry)
        self._style_clear_search_button()

        # Filter bar & list area
        self.filter_bar.configure(bg=c["bg_app"])
        self.tasks_heading_label.configure(bg=c["bg_app"], fg=c["text_dark"])
        self.pill_group.configure(bg=c["bg_app"])
        self._style_filter_buttons()

        self.list_wrapper.configure(bg=c["bg_app"])
        self.list_canvas.configure(bg=c["bg_app"])
        self.tasks_container.configure(bg=c["bg_app"])

        self._style.configure(
            "TaskFlow.Vertical.TScrollbar",
            background=c["scrollbar_thumb"],
            troughcolor=c["scrollbar_bg"],
            bordercolor=c["bg_app"],
            arrowcolor=c["text_muted"],
            relief="flat",
        )
        self._style.map(
            "TaskFlow.Vertical.TScrollbar",
            background=[("active", c["scrollbar_active"])],
        )

        self._render_task_cards()

    def set_theme(self, theme_name: str) -> None:
        """Switch to the specified theme ('light' or 'dark') and persist it."""
        normalized = "dark" if theme_name == "dark" else "light"
        self.current_theme = normalized
        self.colors = get_palette(normalized)
        save_error = self.settings_storage.save_theme(normalized)
        if save_error:
            self._show_feedback(save_error, is_error=True)
        self._apply_theme()

    def toggle_theme(self) -> str:
        """Toggle between Light Mode and Dark Mode and return the new theme name."""
        next_theme = "dark" if self.current_theme == "light" else "light"
        self.set_theme(next_theme)
        return self.current_theme

    def add_task(
        self,
        title: str | None = None,
        description: str | None = None,
        priority: str | None = None,
        due_date: str | None = None,
    ) -> bool:
        """Validate inputs, add a new task, persist, and refresh the UI."""
        raw_title = self.title_entry.get() if title is None else title
        raw_desc = (
            self.desc_text.get("1.0", "end-1c")
            if description is None
            else description
        )
        raw_priority = self.priority_var.get() if priority is None else priority
        raw_due_date = self.due_date_entry.get() if due_date is None else due_date

        try:
            task = Task.create(
                raw_title,
                raw_desc,
                priority=raw_priority,
                due_date=raw_due_date,
            )
        except ValueError as exc:
            message = str(exc)
            self._show_feedback(message, is_error=True)
            if "due date" in message.lower():
                self.due_date_entry.focus_set()
            else:
                self.title_entry.focus_set()
            return False

        self.tasks.insert(0, task)
        self.title_entry.delete(0, "end")
        self.desc_text.delete("1.0", "end")
        self.due_date_entry.delete(0, "end")
        self.priority_var.set(DEFAULT_PRIORITY)
        self._clear_feedback()

        save_error = self.storage.save_tasks(self.tasks)
        if save_error:
            self._show_feedback(save_error, is_error=True)

        self._refresh_ui()
        return True

    def update_task(
        self,
        task_id: str,
        title: str | None = None,
        description: str | None = None,
        priority: str | None = None,
        due_date: Any = _UNSET,
    ) -> bool:
        """Update an existing task's fields, save changes, and refresh the UI."""
        target = self._find_task(task_id)
        if target is None:
            return False

        try:
            new_title = validate_title(title) if title is not None else target.title
            new_description = (
                description.strip() if description is not None else target.description
            )
            new_priority = (
                validate_priority(priority) if priority is not None else target.priority
            )
            new_due_date = (
                validate_due_date(due_date)
                if due_date is not _UNSET
                else target.due_date
            )
        except ValueError as exc:
            self._show_feedback(str(exc), is_error=True)
            return False

        target.title = new_title
        target.description = new_description
        target.priority = new_priority
        target.due_date = new_due_date

        save_error = self.storage.save_tasks(self.tasks)
        if save_error:
            self._show_feedback(save_error, is_error=True)
        else:
            self._clear_feedback()
        self._refresh_ui()
        return True

    def toggle_task(self, task_id: str) -> bool:
        """Toggle a task between completed and pending states."""
        task = self._find_task(task_id)
        if task is None:
            return False

        task.completed = not task.completed
        save_error = self.storage.save_tasks(self.tasks)
        if save_error:
            self._show_feedback(save_error, is_error=True)
        else:
            self._clear_feedback()
        self._refresh_ui()
        return True

    def delete_task(self, task_id: str) -> bool:
        """Delete a task by its ID, save changes, and refresh the UI."""
        remaining = [task for task in self.tasks if task.id != task_id]
        if len(remaining) == len(self.tasks):
            return False

        self.tasks = remaining
        save_error = self.storage.save_tasks(self.tasks)
        if save_error:
            self._show_feedback(save_error, is_error=True)
        else:
            self._clear_feedback()
        self._refresh_ui()
        return True

    def _find_task(self, task_id: str) -> Task | None:
        """Return the task matching task_id, or None if not found."""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def set_filter(self, filter_name: str) -> None:
        """Switch the active task filter and re-render visible cards."""
        if filter_name not in FILTER_OPTIONS:
            return
        self.current_filter = filter_name
        self._style_filter_buttons()
        self._render_task_cards()

    def clear_search(self) -> None:
        """Reset the search bar query."""
        self.search_var.set("")
        self.search_entry.focus_set()

    def _on_search_change(self) -> None:
        """Refresh visible task cards live as the user types in the search bar."""
        self._style_clear_search_button()
        self._render_task_cards()

    def get_counts(self) -> tuple[int, int, int]:
        """Return (total, pending, completed) counts across all tasks."""
        total = len(self.tasks)
        completed = sum(1 for task in self.tasks if task.completed)
        pending = total - completed
        return total, pending, completed

    def get_visible_tasks(self) -> list[Task]:
        """Return tasks matching both the active status filter and search query."""
        if self.current_filter == "Pending":
            filtered = [task for task in self.tasks if not task.completed]
        elif self.current_filter == "Completed":
            filtered = [task for task in self.tasks if task.completed]
        else:
            filtered = list(self.tasks)

        query = self.search_var.get().strip().lower()
        if not query:
            return filtered

        return [
            task
            for task in filtered
            if query in task.title.lower() or query in task.description.lower()
        ]

    def _refresh_ui(self) -> None:
        """Update counters and re-render the task list."""
        total, pending, completed = self.get_counts()
        self.total_var.set(str(total))
        self.pending_var.set(str(pending))
        self.completed_var.set(str(completed))
        self._render_task_cards()

    def _render_task_cards(self) -> None:
        """Clear and rebuild task cards or the empty state inside the list."""
        for child in self.tasks_container.winfo_children():
            child.destroy()
        self._task_card_widgets.clear()

        visible_tasks = self.get_visible_tasks()
        if not visible_tasks:
            self._render_empty_state()
            return

        for task in visible_tasks:
            self._render_single_card(task)

    def _render_empty_state(self) -> None:
        """Show a friendly message when there are no tasks to display."""
        c = self.colors
        query = self.search_var.get().strip()

        if not self.tasks:
            heading = "No tasks yet!"
            body = "Add your first task above to get your day flowing."
        elif query:
            heading = "No matching tasks found."
            body = (
                f'No tasks match "{query}" in {self.current_filter}. '
                "Try another search term or click Clear."
            )
        elif self.current_filter == "Pending":
            heading = "All caught up!"
            body = "You have no pending tasks right now."
        else:
            heading = "No completed tasks yet."
            body = "Mark a task as completed to track your progress here."

        empty_card = RoundedCard(
            self.tasks_container,
            bg_outer=c["bg_app"],
            bg_inner=c["bg_card"],
            border_color=c["border"],
            radius=14,
            pad_x=24,
            pad_y=28,
        )
        empty_card.pack(fill="x", pady=6)
        self._task_card_widgets.append(empty_card)

        tk.Label(
            empty_card.body,
            text=heading,
            font=FONTS["empty_title"],
            fg=c["text_dark"],
            bg=c["bg_card"],
        ).pack(pady=(0, 4))

        tk.Label(
            empty_card.body,
            text=body,
            font=FONTS["empty_body"],
            fg=c["text_muted"],
            bg=c["bg_card"],
            wraplength=520,
            justify="center",
        ).pack()

    def _priority_colors(self, priority: str) -> tuple[str, str]:
        """Return (foreground, background) colors for a priority badge."""
        c = self.colors
        palette = {
            "High": (c["priority_high"], c["priority_high_bg"]),
            "Medium": (c["priority_medium"], c["priority_medium_bg"]),
            "Low": (c["priority_low"], c["priority_low_bg"]),
        }
        return palette.get(priority, palette[DEFAULT_PRIORITY])

    def _make_badge(
        self,
        parent: tk.Misc,
        text: str,
        fg: str,
        bg: str,
        padx: int = 8,
        pady: int = 2,
    ) -> tk.Label:
        """Create a styled pill badge label inside a task card."""
        return tk.Label(
            parent,
            text=text,
            font=FONTS["badge"],
            fg=fg,
            bg=bg,
            padx=padx,
            pady=pady,
        )

    def _render_single_card(self, task: Task) -> None:
        """Render a single rounded task card with badges, edit, and delete actions."""
        c = self.colors
        card_bg = c["bg_card_completed"] if task.completed else c["bg_card"]
        border = c["border"] if task.completed else c["border_strong"]

        card = RoundedCard(
            self.tasks_container,
            bg_outer=c["bg_app"],
            bg_inner=card_bg,
            border_color=border,
            radius=14,
            pad_x=16,
            pad_y=12,
        )
        card.pack(fill="x", pady=(0, 10))
        self._task_card_widgets.append(card)

        row = tk.Frame(card.body, bg=card_bg)
        row.pack(fill="x")

        toggle_btn = tk.Button(
            row,
            text="✓" if task.completed else "○",
            font=("Segoe UI", 12, "bold"),
            width=3,
            bg=c["success_bg"] if task.completed else c["bg_pill"],
            fg=c["success"] if task.completed else c["primary"],
            activebackground=c["bg_pill"],
            activeforeground=c["primary_hover"],
            relief="flat",
            cursor="hand2",
            bd=0,
            command=lambda tid=task.id: self.toggle_task(tid),
        )
        toggle_btn.pack(side="left", anchor="n", padx=(0, 12))

        content = tk.Frame(row, bg=card_bg)
        content.pack(side="left", fill="both", expand=True)

        title_label = tk.Label(
            content,
            text=task.title,
            font=FONTS["card_title_done"] if task.completed else FONTS["card_title"],
            fg=c["text_completed"] if task.completed else c["text_dark"],
            bg=card_bg,
            anchor="w",
            justify="left",
            wraplength=400,
        )
        title_label.pack(fill="x", anchor="w")

        if task.description:
            desc_label = tk.Label(
                content,
                text=task.description,
                font=FONTS["card_desc_done"] if task.completed else FONTS["card_desc"],
                fg=c["text_completed"] if task.completed else c["text_muted"],
                bg=card_bg,
                anchor="w",
                justify="left",
                wraplength=400,
            )
            desc_label.pack(fill="x", anchor="w", pady=(3, 0))

        badges_row = tk.Frame(content, bg=card_bg)
        badges_row.pack(anchor="w", pady=(7, 0))

        status_text = "Completed" if task.completed else "Pending"
        status_badge = self._make_badge(
            badges_row,
            status_text,
            fg=c["success"] if task.completed else c["pending"],
            bg=c["success_bg"] if task.completed else c["pending_bg"],
        )
        status_badge.pack(side="left", padx=(0, 6))

        prio_fg, prio_bg = self._priority_colors(task.priority)
        priority_badge = self._make_badge(
            badges_row,
            f"Priority: {task.priority}",
            fg=prio_fg,
            bg=prio_bg,
        )
        priority_badge.pack(side="left", padx=(0, 6))

        if task.due_date:
            due_badge = self._make_badge(
                badges_row,
                f"Due: {task.due_date}",
                fg=c["due_text"],
                bg=c["due_bg"],
            )
            due_badge.pack(side="left", padx=(0, 6))

        if task.is_overdue():
            overdue_badge = self._make_badge(
                badges_row,
                "Overdue",
                fg=c["overdue"],
                bg=c["overdue_bg"],
            )
            overdue_badge.pack(side="left")

        actions_frame = tk.Frame(row, bg=card_bg)
        actions_frame.pack(side="right", anchor="n", padx=(10, 0))

        edit_btn = tk.Button(
            actions_frame,
            text="Edit",
            font=FONTS["small_button"],
            bg=c["secondary_btn_bg"],
            fg=c["secondary_btn_fg"],
            activebackground=c["secondary_btn_hover"],
            activeforeground=c["secondary_btn_fg"],
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=4,
            bd=0,
            command=lambda tid=task.id: self.open_edit_dialog(tid),
        )
        edit_btn.pack(side="left", padx=(0, 6))

        delete_btn = tk.Button(
            actions_frame,
            text="Delete",
            font=FONTS["small_button"],
            bg=c["danger_bg"],
            fg=c["danger"],
            activebackground=c["danger_hover"],
            activeforeground=c["danger"],
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=4,
            bd=0,
            command=lambda tid=task.id: self.delete_task(tid),
        )
        delete_btn.pack(side="left")

    def open_edit_dialog(self, task_id: str) -> tk.Toplevel | None:
        """Open a themed modal dialog to edit an existing task."""
        task = self._find_task(task_id)
        if task is None:
            return None

        if (
            self._active_edit_dialog is not None
            and self._active_edit_dialog.winfo_exists()
        ):
            self._active_edit_dialog.destroy()

        c = self.colors
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Task")
        dialog.configure(bg=c["bg_app"])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        self._active_edit_dialog = dialog

        body_card = RoundedCard(
            dialog,
            bg_outer=c["bg_app"],
            bg_inner=c["bg_card"],
            border_color=c["border_strong"],
            radius=14,
            pad_x=18,
            pad_y=16,
        )
        body_card.pack(fill="both", expand=True, padx=16, pady=16)

        tk.Label(
            body_card.body,
            text="Edit Task",
            font=FONTS["section"],
            fg=c["text_dark"],
            bg=c["bg_card"],
        ).pack(anchor="w", pady=(0, 10))

        tk.Label(
            body_card.body,
            text="Title *",
            font=FONTS["badge"],
            fg=c["text_muted"],
            bg=c["bg_card"],
        ).pack(anchor="w")

        edit_title_entry = tk.Entry(
            body_card.body,
            width=44,
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
        )
        self._style_entry_widget(edit_title_entry)
        edit_title_entry.insert(0, task.title)
        edit_title_entry.pack(fill="x", ipady=6, pady=(3, 8))

        tk.Label(
            body_card.body,
            text="Description (optional)",
            font=FONTS["badge"],
            fg=c["text_muted"],
            bg=c["bg_card"],
        ).pack(anchor="w")

        edit_desc_text = tk.Text(
            body_card.body,
            height=3,
            width=44,
            font=FONTS["input"],
            relief="flat",
            wrap="word",
            highlightthickness=1,
            padx=6,
            pady=5,
        )
        self._style_entry_widget(edit_desc_text)
        edit_desc_text.insert("1.0", task.description)
        edit_desc_text.pack(fill="x", pady=(3, 8))

        tk.Label(
            body_card.body,
            text="Priority",
            font=FONTS["badge"],
            fg=c["text_muted"],
            bg=c["bg_card"],
        ).pack(anchor="w")

        edit_priority_var = tk.StringVar(value=task.priority)
        edit_priority_menu = tk.OptionMenu(
            body_card.body,
            edit_priority_var,
            *PRIORITY_LEVELS,
        )
        edit_priority_menu.configure(
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
            bd=0,
            anchor="w",
            cursor="hand2",
            padx=10,
            pady=4,
        )
        self._style_option_menu(edit_priority_menu)
        edit_priority_menu.pack(fill="x", pady=(3, 8))

        tk.Label(
            body_card.body,
            text="Due Date (YYYY-MM-DD, leave blank to clear)",
            font=FONTS["badge"],
            fg=c["text_muted"],
            bg=c["bg_card"],
        ).pack(anchor="w")

        due_row = tk.Frame(body_card.body, bg=c["bg_card"])
        due_row.pack(fill="x", pady=(3, 8))

        edit_due_entry = tk.Entry(
            due_row,
            font=FONTS["input"],
            relief="flat",
            highlightthickness=1,
        )
        self._style_entry_widget(edit_due_entry)
        if task.due_date:
            edit_due_entry.insert(0, task.due_date)
        edit_due_entry.pack(side="left", fill="x", expand=True, ipady=5)

        tk.Button(
            due_row,
            text="Clear",
            font=FONTS["small_button"],
            bg=c["secondary_btn_bg"],
            fg=c["secondary_btn_fg"],
            activebackground=c["secondary_btn_hover"],
            activeforeground=c["secondary_btn_fg"],
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=4,
            bd=0,
            command=lambda: edit_due_entry.delete(0, "end"),
        ).pack(side="right", padx=(8, 0))

        error_var = tk.StringVar(value="")
        tk.Label(
            body_card.body,
            textvariable=error_var,
            font=FONTS["subtitle"],
            fg=c["danger"],
            bg=c["bg_card"],
            anchor="w",
            wraplength=360,
        ).pack(fill="x", pady=(2, 8))

        btn_row = tk.Frame(body_card.body, bg=c["bg_card"])
        btn_row.pack(fill="x")

        def on_save() -> None:
            new_title = edit_title_entry.get()
            new_desc = edit_desc_text.get("1.0", "end-1c")
            new_prio = edit_priority_var.get()
            new_due = edit_due_entry.get()
            try:
                validate_title(new_title)
                validate_priority(new_prio)
                validate_due_date(new_due)
            except ValueError as exc:
                error_var.set(str(exc))
                return

            if self.update_task(
                task.id,
                title=new_title,
                description=new_desc,
                priority=new_prio,
                due_date=new_due,
            ):
                dialog.destroy()

        tk.Button(
            btn_row,
            text="Cancel",
            font=FONTS["small_button"],
            bg=c["secondary_btn_bg"],
            fg=c["secondary_btn_fg"],
            activebackground=c["secondary_btn_hover"],
            activeforeground=c["secondary_btn_fg"],
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=6,
            bd=0,
            command=dialog.destroy,
        ).pack(side="left")

        tk.Button(
            btn_row,
            text="Save Changes",
            font=FONTS["button"],
            bg=c["primary"],
            fg="#FFFFFF",
            activebackground=c["primary_hover"],
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=6,
            bd=0,
            command=on_save,
        ).pack(side="right")

        edit_title_entry.focus_set()
        return dialog
