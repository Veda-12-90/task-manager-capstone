# Architecture

Task Manager is a single-process Flask application that serves both a JSON API and a single-page HTML UI, and stores tasks in a local SQLite file.

> **Basis of this document:** the repository as of commit `24c4fc5`. Everything under "Implemented" is taken from the source files. Anything marked **Assumption** or **Not implemented** is explicitly *not* part of the current code.

## 1. System context and component diagram

```mermaid
flowchart LR
    User(["User"])

    subgraph Browser["Web browser"]
        UI["static/index.html<br/>HTML + CSS + vanilla JavaScript<br/>(fetch API)"]
    end

    CDN["jsDelivr CDN<br/>Bootstrap 5.3.0<br/>Bootstrap Icons 1.10.5"]

    subgraph Flask["Flask application (one Python process)"]
        APP["app.py<br/>create_app()<br/>serves GET /"]
        ROUTES["routes.py<br/>Blueprint 'routes'<br/>/tasks endpoints"]
        SVC["services.py<br/>TaskService<br/>validate_title / validate_completed"]
        DB["database.py<br/>engine, SessionLocal, init_db()"]
        MODEL["models.py<br/>Task (SQLAlchemy model)"]
    end

    FILE[("SQLite file<br/>tasks.db")]

    User --> UI
    UI -- "GET / (HTML page)" --> APP
    UI -. "CSS / JS / icon fonts" .-> CDN
    UI -- "fetch: JSON over HTTP<br/>GET, POST, PUT, DELETE /tasks" --> ROUTES
    APP -- "registers blueprint" --> ROUTES
    ROUTES -- "calls" --> SVC
    SVC -- "opens a session per operation" --> DB
    SVC -- "reads / writes" --> MODEL
    DB -- "SQLAlchemy engine" --> FILE
    MODEL -. "table definition used by init_db()" .-> DB
```

## 2. Layering

```mermaid
flowchart TB
    P["Presentation<br/>static/index.html"]
    A["HTTP / API layer<br/>app.py, routes.py"]
    B["Business logic layer<br/>services.py"]
    D["Data access layer<br/>database.py, models.py"]
    S[("SQLite: tasks.db")]

    P --> A --> B --> D --> S
```

Each layer only calls the one directly below it. `routes.py` never touches the database, and `services.py` never touches Flask objects.

## 3. Component overview (Implemented)

| Component | File | Responsibility | Key symbols |
|---|---|---|---|
| Application factory | `app.py` | Builds the Flask app, serves `index.html` at `/`, registers the API blueprint. Running the file directly starts the dev server with `debug=True`. | `create_app()` |
| API layer | `routes.py` | Defines the five `/tasks` endpoints, parses request JSON, converts the deadline string to a `date`, and maps service exceptions to HTTP status codes and JSON bodies. Calls `init_db()` once when the module is imported. | `bp`, `list_tasks`, `get_task`, `create_task`, `update_task`, `delete_task`, `format_date`, `not_found` |
| Business logic | `services.py` | Validates input and performs create, read, update and delete through SQLAlchemy sessions. Defines the two domain exceptions. | `TaskService`, `validate_title`, `validate_completed`, `TaskNotFoundError`, `ValidationError`, `MAX_TITLE_LENGTH = 100` |
| Persistence setup | `database.py` | Creates the SQLAlchemy engine from `DATABASE_URL` (default `sqlite:///tasks.db`), the session factory, and `init_db()`. | `engine`, `SessionLocal`, `init_db()` |
| Data model | `models.py` | Declares the `tasks` table and converts a row to a JSON-ready dict. | `Base`, `Task`, `Task.to_dict()` |
| User interface | `static/index.html` | One page: add-task form, inline edit form, task list, error areas. Talks to the API with `fetch`. Computes the "overdue" label in the browser. | `loadTasks`, `toggleComplete`, `deleteTask`, `editTask` |

## 4. Runtime and deployment view (Implemented)

- **Start command:** `python app.py`. Flask's default address is `http://127.0.0.1:5000/`.
- **One process, one origin:** the page and the API are served by the same Flask process, so the browser needs no CORS configuration.
- **Database location:** `sqlite:///tasks.db` is a *relative* path, so `tasks.db` is created in the directory the process is started from. The table is created on first import of `routes.py`.
- **Configuration:** the only setting is the `DATABASE_URL` environment variable. It is used by the tests to point at a temporary database.
- **Static files:** `static_url_path=""` means files in `static/` are also reachable at the site root (for example `/index.html`).
- **External dependency at runtime:** the browser loads Bootstrap CSS/JS and Bootstrap Icons from the jsDelivr CDN. The page's own JavaScript does not use Bootstrap's JS, but the `d-none` class that hides the error and edit panels comes from the Bootstrap CSS.

## 5. Build, test and packaging tooling (Implemented, development only)

```mermaid
flowchart LR
    subgraph Tests["pytest (run with Python 3.12)"]
        T1["test_routes.py<br/>API tests"]
        T2["test_api_validation.py<br/>validation + JSON error tests"]
        T3["tests/ui/<br/>Playwright browser tests"]
        CF["conftest.py<br/>sets DATABASE_URL to a temp SQLite file"]
    end
    FEAT["tests/features/*.feature<br/>Gherkin specifications<br/>(not executed)"]
    BUILD["build.py<br/>runs pytest, then zips the app"]
    ZIP[/"dist/task-manager.zip"/]

    CF --> T1 & T2 & T3
    BUILD --> Tests
    BUILD --> ZIP
```

- `conftest.py` sets `DATABASE_URL` before any application module is imported, so tests never use the real `tasks.db`.
- `tests/ui/conftest.py` starts the real Flask app on a free local port, replaces the CDN files with a small stub, and fixes the browser date to 2026-12-15 for the overdue checks.
- `build.py` stops if any test fails. Otherwise it writes `dist/task-manager.zip` containing only runtime files (`app.py`, `database.py`, `models.py`, `routes.py`, `services.py`, `requirements.txt`, `README.md`, `static/`).
- The `.feature` files in `tests/features/` describe the three Jira stories (EPMCDMETST-79312, -79313, -79314). No tool in the repository executes them.

## 6. Cross-cutting concerns

| Concern | Current implementation |
|---|---|
| Validation | In `services.py` (title, completed) and `routes.py` (deadline format). The browser also sets `maxlength="100"` and `required` on the add-task title field as a convenience only. |
| Error handling | Task-related errors are JSON: `{"error": "<message>"}` with status 400 or 404. Unknown URLs and unsupported methods use Flask's default HTML 404 / 405 pages. |
| Transactions | One SQLAlchemy session per service call; commit on success, session closed in `finally`. A rejected update is never committed. |
| Testing | pytest API tests, pytest validation tests, Playwright UI tests (see section 5). |
| Date handling | The API stores and returns dates as `YYYY-MM-DD`. "Overdue" is calculated only in the browser, using the browser's local date. |

## 7. Not implemented (do not assume these exist)

- Authentication, authorization, or user accounts (all tasks are visible to everyone who can reach the server).
- Pagination, search, filtering, or explicit sorting of the task list (`get_all_tasks` has no `ORDER BY`).
- Database migrations (adding a column to an existing `tasks.db` would not happen automatically; `create_all` only creates missing tables).
- Logging configuration, metrics, health-check endpoint.
- Production server configuration (the app is started with Flask's development server and `debug=True`).
- CORS configuration, rate limiting, HTTPS.
- Server-side storage or API field for "overdue" (it is a browser-side display rule).

## 8. Assumptions

These are statements that follow from how the code is used but are not enforced or written down anywhere in the repository:

- **Assumption:** the application is meant for a single user or a small trusted group on a local machine.
- **Assumption:** there is one running instance; the code has no locking or concurrency control beyond what SQLite provides.
