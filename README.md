# TaskFlow – Modern Desktop To-Do List Application

A modern and user-friendly desktop task management application built using **Python and Tkinter**. TaskFlow helps users organize daily activities, manage priorities, track deadlines and stay productive through a clean and intuitive interface.

## ✨ Features

- **Task Management** – Create, edit, complete and delete tasks.
- **Task Priorities** – Organize tasks using High, Medium and Low priority levels.
- **Due Dates** – Set deadlines and identify overdue tasks.
- **Search Functionality** – Quickly find tasks by searching titles and descriptions.
- **Task Filtering** – Filter tasks by All, Pending and Completed status.
- **Dashboard Statistics** – View total, pending and completed task counts.
- **Dark Mode** – Switch between Light Mode and Dark Mode.
- **Data Persistence** – Automatically save tasks locally using JSON storage.
- **Input Validation** – Handle empty task titles and invalid data.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Tkinter | Desktop graphical user interface |
| JSON | Local data storage |
| Unittest | Automated testing |
| Git & GitHub | Version control and source code management |

## 📸 Application Screenshots

### Light Mode
_Add a screenshot of the TaskFlow light theme here._

### Dark Mode
_Add a screenshot of the TaskFlow dark theme here._

## 📁 Project Structure

```text
TaskFlow/
│
├── app.py
├── main.py
├── models.py
├── storage.py
├── theme.py
├── test_taskflow.py
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.x
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/lalindi-galwatta-04/TaskFlow.git
```

### 2. Navigate to the Project Directory

```bash
cd TaskFlow
```

### 3. Run the Application

```bash
python main.py
```

On Windows, you can also use:

```powershell
py main.py
```

## 🧪 Testing

TaskFlow includes automated tests using Python's `unittest` framework.

Run the test suite using:

```bash
python -m unittest test_taskflow.py
```

The tests cover task management, validation, filtering, data persistence and other application functionality.

## 💾 Data Storage

TaskFlow uses a local JSON file to store task information.

- Tasks are saved automatically.
- Existing tasks are loaded when the application starts.
- Task completion status and other task details are preserved between sessions.

Personal task data is stored locally and excluded from the GitHub repository.

## 🎯 Project Objectives

This project was developed to strengthen practical knowledge of:

- Python application development.
- Object-oriented programming.
- Desktop UI design using Tkinter.
- File handling and JSON data persistence.
- Software testing and debugging.
- Git and GitHub version control.

## 👩‍💻 Author

**Lalindi Galwatta**

GitHub: [@lalindi-galwatta-04](https://github.com/lalindi-galwatta-04)

---

⭐ If you find this project interesting, consider giving the repository a star!

**Built with Python and a passion for productivity. 💜**
