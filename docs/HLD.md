# High-Level Design (HLD)

> **Basis of this document:** the repository as of commit `24c4fc5`. Sections 1-6 describe what the code does today. Section 7 lists what is *not* built, and section 8 lists assumptions. See `architecture.md` for the component diagram and `LLD.md` for per-module detail.

## 1. Purpose and scope

Task Manager lets a user keep a to-do list in the browser. A task has a title, an optional deadline, and a completed flag.

**Implemented capabilities**

| Capability | Where it is implemented | Jira story |
|---|---|---|
| Create, list, view, update, delete tasks (REST API) | `routes.py`, `services.py` | - |
| Single-page web UI served by the same app | `static/index.html`, `app.py` | - |
| Title validation on the server: required, trimmed, 1 to 100 characters | `services.validate_title` | EPMCDMETST-79314 |
| Edit a task in an on-page form (not a browser prompt) | `static/index.html` | EPMCDMETST-79313 |
| Optional deadline on a task; clearing a deadline | `models.py`, `routes.format_date`, `services.update_task`, UI | EPMCDMETST-79312 |
| "OVERDUE" indicator for open tasks with a past deadline | `static/index.html` (browser-side) | EPMCDMETST-79312 |
| JSON 400 / 404 error responses, `completed` and `deadline` type checks | `routes.py`, `services.py` | follow-up fixes |

## 2. Technology stack

| Area | Technology | Version (from the repository) | Notes |
|---|---|---|---|
| Language | Python | 3.8+ to run the app (README); 3.12 or older for the test suite | The pinned `pytest==7.3.1` fails on Python 3.14. |
| Web framework | Flask | `2.2.2` (pinned) | Application factory + one Blueprint. |
| WSGI toolkit | Werkzeug | `2.2.2` (pinned) | Also used by the UI tests to run a live server. |
| ORM | SQLAlchemy | `>=2.0,<3.0` | 2.0-style `DeclarativeBase`; installed during verification: 2.1.10. |
| Database | SQLite | bundled with Python | File `tasks.db`. |
| Front end | HTML, CSS, vanilla JavaScript | - | No build step, no JavaScript framework. |
| UI styling | Bootstrap and Bootstrap Icons via CDN | `5.3.0` and `1.10.5` | Loaded from jsDelivr at page load. |
| API tests | pytest | `7.3.1` (pinned) | `test_routes.py`, `test_api_validation.py`. |
| UI tests | pytest-playwright | `0.10.0` (pinned in `requirements-ui-test.txt`) | Playwright 1.66.0 and Chromium were resolved at install time. |
| Packaging | `build.py` (standard library only) | - | Runs pytest, then writes `dist/task-manager.zip`. |

## 3. Logical architecture

```mermaid
flowchart LR
    B["Browser<br/>index.html + JS"] -- "HTTP, JSON" --> R["API layer<br/>routes.py"]
    R --> S["Service layer<br/>services.py"]
    S --> D["Data layer<br/>database.py + models.py"]
    D --> F[("tasks.db")]
```

Responsibilities in one line each:

- **Browser:** renders the task list, collects input, calls the API, shows error messages, and decides whether a task is displayed as overdue.
- **API layer:** translates HTTP requests into service calls and exceptions into JSON error responses.
- **Service layer:** the only place where task rules are enforced and database sessions are used.
- **Data layer:** engine, session factory, and the `Task` table definition.

## 4. Data model (high level)

One entity, `Task`:

| Field | Type | Meaning |
|---|---|---|
| `id` | integer | Primary key, assigned by the database. |
| `title` | text, required | 1 to 100 characters after trimming (enforced by the service, not by the database). |
| `deadline` | date, optional | Sent and returned as `YYYY-MM-DD`; `null` means no deadline. |
| `completed` | boolean | `false` for a new task unless the client sends `true`. |

There are no other entities and no relationships.

## 5. Data flows

### 5.1 Load the page

```mermaid
sequenceDiagram
    actor U as User
    participant B as Browser
    participant F as Flask (app.py / routes.py)
    participant S as TaskService
    participant DB as SQLite

    U->>B: open http://127.0.0.1:5000/
    B->>F: GET /
    F-->>B: static/index.html
    B->>F: GET /tasks (DOMContentLoaded)
    F->>S: get_all_tasks()
    S->>DB: SELECT all rows from tasks
    DB-->>S: rows
    S-->>F: Task objects
    F-->>B: 200, JSON list
    B->>B: render each task; mark OVERDUE if open and deadline is before today
```

### 5.2 Create a task

```mermaid
sequenceDiagram
    actor U as User
    participant B as Browser
    participant R as routes.create_task
    participant S as TaskService
    participant DB as SQLite

    U->>B: type title, optional deadline, click "Add Task"
    Note over B: browser blocks an empty title (required attribute)
    B->>R: POST /tasks {title, deadline or null}
    R->>R: body must be a JSON object with "title"
    R->>R: format_date(deadline)
    R->>S: create_task(title, deadline, completed=False)
    S->>S: validate_title, validate_completed
    alt valid
        S->>DB: INSERT + COMMIT
        S-->>R: Task
        R-->>B: 201 + task JSON
        B->>B: clear inputs, reload list (GET /tasks)
    else ValidationError
        S-->>R: raises ValidationError
        R-->>B: 400 {"error": "..."}
        B->>B: show message in the red alert above the form
    end
```

### 5.3 Edit a task (edit form)

```mermaid
sequenceDiagram
    actor U as User
    participant B as Browser
    participant R as routes.update_task
    participant S as TaskService
    participant DB as SQLite

    U->>B: click "Edit" on a task
    B->>B: fill edit form with the task's title and deadline, show it
    U->>B: change values, click "Save Changes"
    B->>R: PUT /tasks/{id} {title, deadline or null}
    R->>R: body must be a JSON object; format_date(deadline)
    R->>S: update_task(id, title, deadline, completed=None, update_deadline=True)
    S->>DB: load task
    alt task missing
        R-->>B: 404 {"error": "Task not found."}
    else invalid title or deadline
        R-->>B: 400 {"error": "..."}
        B->>B: show message inside the edit form, keep it open
    else valid
        S->>DB: COMMIT
        R-->>B: 200 + task JSON
        B->>B: hide edit form, reload list
    end
```

"Cancel" hides the form and sends nothing to the server.

### 5.4 Complete and delete

- **Toggle completed:** the checkbox sends `PUT /tasks/{id}` with `{"completed": true|false}` only. Because `deadline` is not in the body, the stored deadline is left unchanged. The list is then reloaded.
- **Delete:** the Delete button sends `DELETE /tasks/{id}` (204 on success), then the list is reloaded. There is no confirmation dialog.

### 5.5 Overdue indicator

Computed in the browser each time the list is rendered:

```
overdue = (task.completed is false) AND (task.deadline < today's local date as YYYY-MM-DD)
```

A deadline equal to today is not overdue. A completed task is never shown as overdue. The server does not return or store an overdue value.

## 6. Quality attributes (what exists)

| Attribute | What the code provides |
|---|---|
| Correctness / validation | Server-side checks for title, deadline format and type, and `completed` type; rejected requests do not change stored data. |
| Testability | Isolated temporary test database (`conftest.py`); API tests, validation tests, and Playwright UI tests (51 tests in total at the time of writing). |
| Portability | Single Python process, SQLite file, no external services except the CDN used by the page. |
| Maintainability | Four small modules with a one-way dependency chain (routes -> services -> database/models). |
| Packaging | `build.py` produces a ZIP of runtime files after a passing test run. |

## 7. Not implemented

Authentication and users, pagination/search/filter/sort, task priorities or categories, recurring tasks, reminders or notifications, database migrations, production web server configuration, logging/monitoring, delete confirmation, and any API for "overdue" tasks.

## 8. Assumptions and open points

- **Assumption:** intended for local or small-team use; no multi-user or high-traffic requirements are written down anywhere in the repository.
- **Assumption:** the CDN is reachable when users open the page; there is no local copy of Bootstrap.
- **Observation:** the edit form is an inline panel at the top of the card; no Bootstrap modal is used.
