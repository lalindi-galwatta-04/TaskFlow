"""Entry point for the TaskFlow desktop application."""

import tkinter as tk

from app import TaskFlowApp


def main() -> None:
    """Create the root Tkinter window and run TaskFlow."""
    root = tk.Tk()
    TaskFlowApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
