# Flask Task Manager

A combined Flask API and built‑in web UI for creating, reading, updating, and deleting to‑do tasks with optional deadlines.

## Features

* **REST API** for tasks (`/tasks`): create, list, view, update, delete.
* **Web UI** served at `/`: add, edit, complete, and remove tasks, including setting an optional **deadline**, with a modern Bootstrap design.
* **Single origin**—no CORS required: back end and front end run together.
* **SQLite** persistence in `tasks.db`, auto‑initialized on first launch.

## Tech Stack

* Python 3.x
* Flask (2.2.2)
* SQLAlchemy (2.0.x)
* SQLite
* Bootstrap 5 + Bootstrap Icons (front‑end)

## Project Structure

```
.
├── app.py             # Entry point: configures Flask, serves static UI, registers routes
├── database.py        # DB engine, session setup & init_db()
├── models.py          # SQLAlchemy Task model (includes title, optional deadline, completed)
├── routes.py          # Blueprint: API endpoints (GET/POST/PUT/DELETE /tasks)
├── services.py        # TaskService: business logic & ORM calls
├── static/            # Front‑end assets
│   └── index.html     # Single‑page UI, interacts with API (includes deadline picker)
├── requirements.txt   # Python dependencies
├── requirements-ui-test.txt  # Extra dependencies for Playwright UI tests
├── conftest.py        # Pytest setup: isolated temporary test database
├── test_routes.py     # Pytest suite for API endpoints (tests include deadline field)
├── test_api_validation.py  # Pytest suite for validation and JSON error responses
├── tests/
│   ├── features/      # Gherkin scenarios for the Jira stories (specifications)
│   └── ui/            # Playwright browser tests
└── build.py           # Runs all tests and packages the app into dist/task-manager.zip
```

> **Note:** `tasks.db` is created automatically via `init_db()` when you start the app.

## Prerequisites

* **Git** (for cloning & updates)

  * Ubuntu/Debian: `sudo apt-get update && sudo apt-get install git`
  * macOS (Homebrew): `brew install git`
  * Windows: [Download Git](https://git-scm.com/download/win)
* **Python 3.8+** to run the app. To run the test suite use **Python 3.12 or older**: the pinned `pytest==7.3.1` does not work on Python 3.14.

## Setup & Git Commands

```bash
# Clone the repo (first time)
git clone git@github.com:<your-username>/task-manager.git
cd task-manager

# Pull latest changes
git pull origin master

# (Optional) Virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

On Windows, create and activate the virtual environment with:

```bash
python -m venv venv
venv\Scripts\activate            # Command Prompt / PowerShell
source venv/Scripts/activate     # Git Bash

pip install -r requirements.txt
```

## Running Locally

```bash
python app.py
```

* Opens server on **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)**
* API at `/tasks`
* UI at `/` (renders `static/index.html`)
* The SQLite database `tasks.db` is created in the project folder on first start.
* `app.py` starts Flask with `debug=True`, which is meant for local development only. Use a production WSGI server for a real deployment.
* To use a different database, set the `DATABASE_URL` environment variable (default: `sqlite:///tasks.db`) before starting the app.

## Web UI Usage

1. Navigate to **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)** in your browser.
2. Add a new task via the **Task Title** field, set an optional **Deadline**, then click **+**.
3. Toggle a task’s completion with the checkbox.
4. Edit a task’s **title** or **deadline** with the **✏️ Edit** button (opens an inline edit panel).
5. Remove a task with the **🗑️ Delete** button.

## API Endpoints

All endpoints accept and return JSON.  Responses now include an optional `deadline` field in ISO format (`YYYY-MM-DD`).

| Method | Endpoint      | Description                                      | Request Body                                                           | Response                                 |
| ------ | ------------- | ------------------------------------------------ | ---------------------------------------------------------------------- | ---------------------------------------- |
| GET    | `/tasks`      | List all tasks                                   | *None*                                                                 | `[{id, title, deadline, completed}, …]`  |
| GET    | `/tasks/<id>` | Retrieve a single task                           | *None*                                                                 | `{id, title, deadline, completed}`       |
| POST   | `/tasks`      | Create a new task                                | `{"title": string, "deadline"?: "YYYY-MM-DD"}`                         | `{id, title, deadline, completed}` (201) |
| PUT    | `/tasks/<id>` | Update title, deadline, and/or completion status | `{"title"?: string, "deadline"?: "YYYY-MM-DD", "completed"?: boolean}` | `{id, title, deadline, completed}`       |
| DELETE | `/tasks/<id>` | Delete a task                                    | *None*                                                                 | *Empty body* (204)                       |

### Validation rules

| Field       | Rules                                                                                                                                                  |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `title`     | Required on create. Must be a string; leading and trailing whitespace is trimmed; the trimmed title must be 1 to 100 characters. On update it is optional. |
| `deadline`  | Optional. A string in `YYYY-MM-DD` format, or `null` / `""` for no deadline. On update, omit the field to keep the current deadline; send `null` or `""` to clear it. |
| `completed` | Optional. Must be a JSON boolean (`true` or `false`). On update, omit the field (or send `null`) to leave it unchanged. On create, `null` is rejected.  |

### Error responses

All errors are returned as JSON in the form `{"error": "<message>"}`.

| Status | When                                                              | Example message                                              |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------ |
| 400    | Title missing, empty, whitespace-only, or not a string            | `Title is required.` / `Title must be a string.`             |
| 400    | Title longer than 100 characters                                  | `Title must not exceed 100 characters.`                      |
| 400    | Deadline not in `YYYY-MM-DD` format (or not a real date)          | `Invalid date format for deadline; expected YYYY-MM-DD`      |
| 400    | Deadline is not a string (for example a number or boolean)        | `Deadline must be a string in YYYY-MM-DD format.`            |
| 400    | `completed` is not `true` or `false`                              | `Completed must be true or false.`                           |
| 400    | Request body is not a JSON object                                 | `Title is required.` (create) / `Invalid JSON request.` (update) |
| 404    | `GET`, `PUT` or `DELETE` on a task id that does not exist         | `Task not found.`                                            |

A rejected request never changes the stored task. Unknown URLs and unsupported methods still return Flask's default HTML 404 / 405 pages.

```bash
# 400: title too long
curl -X POST http://127.0.0.1:5000/tasks -H "Content-Type: application/json" \
     -d "{\"title\": \"$(printf 'A%.0s' {1..101})\"}"
# {"error": "Title must not exceed 100 characters."}

# 404: unknown task
curl http://127.0.0.1:5000/tasks/99999
# {"error": "Task not found."}
```

### Example cURL

```bash
# Create with deadline
echo '{"title":"Buy milk","deadline":"2027-07-31"}' \
  | curl -X POST http://127.0.0.1:5000/tasks \
         -H "Content-Type: application/json" \
         -d @-

# Create without deadline
echo '{"title":"Walk dog"}' \
  | curl -X POST http://127.0.0.1:5000/tasks \
         -H "Content-Type: application/json" \
         -d @-

# Update title & deadline
echo '{"title":"Pay bills","deadline":"2027-08-05"}' \
  | curl -X PUT http://127.0.0.1:5000/tasks/1 \
         -H "Content-Type: application/json" \
         -d @-

# Mark complete
echo '{"completed":true}' \
  | curl -X PUT http://127.0.0.1:5000/tasks/1 \
         -H "Content-Type: application/json" \
         -d @-

# Delete task
curl -X DELETE http://127.0.0.1:5000/tasks/1
```

## Testing

Run the Pytest suite to verify API functionality (including deadline handling):

```bash
pytest test_routes.py
```

Run the validation and JSON error-response tests:

```bash
pytest test_api_validation.py
```

All tests run against an isolated temporary SQLite database configured in `conftest.py`, so they never touch your real `tasks.db`.

### UI tests (Playwright)

Browser tests in `tests/ui/` cover the main user journeys: creating tasks, title validation, the edit form, adding / updating / clearing deadlines, and overdue indicators.

```bash
# One-time setup (use a Python 3.12 virtual environment)
pip install -r requirements-ui-test.txt
python -m playwright install chromium     # downloads the Chromium browser (~150 MB)

# Run the UI tests (headless)
pytest tests/ui

# Watch the browser while the tests run
pytest tests/ui --headed --slowmo 300
```

The UI tests start the real Flask app on a free local port, reset the temporary database before every test, and fix the browser date at 2026-12-15 so the overdue checks give the same result on any day. Bootstrap's CDN files are replaced by a small stub, so the tests also run offline.

### Run everything

```bash
pytest
```

This runs the API tests, validation tests and UI tests together. The Gherkin files in `tests/features/` are written specifications of the stories; they are not executed.

## Build

`build.py` runs the full test suite and then packages the app into a deployable ZIP:

```bash
python build.py
```

* Run it from the project root, in the Python 3.12 environment that has the UI test dependencies installed.
* If any test fails, the build stops and no ZIP is created.
* Output: `dist/task-manager.zip` (the `dist/` folder is git-ignored).
* The ZIP contains `app.py`, `database.py`, `models.py`, `routes.py`, `services.py`, `requirements.txt`, `README.md` and `static/`, all under a `task-manager/` folder.
* The ZIP excludes the virtual environment, databases, caches, tests and Git files.

To run the packaged app on another machine:

```bash
# Git Bash / Linux / macOS
unzip task-manager.zip && cd task-manager
pip install -r requirements.txt
python app.py
```

```powershell
# Windows PowerShell
Expand-Archive task-manager.zip -DestinationPath .
cd task-manager
pip install -r requirements.txt
python app.py
```

## Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/foo`
3. Commit: `git commit -m 'Add foo'`
4. Push: `git push origin feature/foo`
5. Open a Pull Request

## License

Released under the MIT License.
