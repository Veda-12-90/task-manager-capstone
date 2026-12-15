# Low-Level Design (LLD)

> **Basis of this document:** the source files at commit `24c4fc5`. Section 8 lists behaviours observed in the code that are easy to miss; they are descriptions, not recommendations. Items labelled **Assumption** are not enforced by the code.

## 1. Module catalogue

| Module | Depends on | Public contents |
|---|---|---|
| `app.py` | `flask`, `routes` | `create_app() -> Flask` |
| `routes.py` | `flask`, `database.init_db`, `services`, `datetime` | `bp` (Blueprint), `service` (TaskService instance), `format_date`, `not_found`, five route functions |
| `services.py` | `database.SessionLocal`, `models.Task` | `MAX_TITLE_LENGTH`, `TaskNotFoundError`, `ValidationError`, `validate_title`, `validate_completed`, `TaskService` |
| `database.py` | `sqlalchemy`, `models.Base` | `DATABASE_URL`, `engine`, `SessionLocal`, `init_db()` |
| `models.py` | `sqlalchemy` | `Base`, `Task` |
| `static/index.html` | Bootstrap CDN | page markup, styles, and the script described in section 6 |

Import chain: `app -> routes -> (database, services) ; services -> (database, models) ; database -> models`.

```mermaid
classDiagram
    class Task {
        +int id
        +str title
        +date deadline
        +bool completed
        +to_dict() dict
    }
    class TaskService {
        +get_all_tasks() list~Task~
        +get_task(task_id) Task
        +create_task(title, deadline, completed) Task
        +update_task(task_id, title, deadline, completed, update_deadline) Task
        +delete_task(task_id) None
    }
    class ValidationError
    class TaskNotFoundError
    class routes {
        +list_tasks()
        +get_task(task_id)
        +create_task()
        +update_task(task_id)
        +delete_task(task_id)
        +format_date(value) date
        +not_found()
    }
    class database {
        +DATABASE_URL
        +engine
        +SessionLocal
        +init_db()
    }

    routes ..> TaskService : calls
    routes ..> ValidationError : catches
    routes ..> TaskNotFoundError : catches
    TaskService ..> Task : creates and queries
    TaskService ..> database : uses SessionLocal
    TaskService ..> ValidationError : raises
    TaskService ..> TaskNotFoundError : raises
    database ..> Task : create_all via Base metadata
```

## 2. API specification

Base URL when started with `python app.py`: `http://127.0.0.1:5000`. Request and response bodies are JSON. A task object is:

```json
{"id": 1, "title": "Pay bills", "deadline": "2026-12-20", "completed": false}
```

`deadline` is `null` when no deadline is set.

| Method and path | Request body | Success | Errors |
|---|---|---|---|
| `GET /` | - | 200, `index.html` | - |
| `GET /tasks` | - | 200, JSON array of task objects (no explicit ordering) | - |
| `GET /tasks/<int:id>` | - | 200, task object | 404 `Task not found.` |
| `POST /tasks` | `{"title": str (required), "deadline"?: "YYYY-MM-DD" or null or "", "completed"?: bool}` | 201, task object | 400 (see section 4) |
| `PUT /tasks/<int:id>` | any subset of `{"title", "deadline", "completed"}` | 200, task object | 400, 404 |
| `DELETE /tasks/<int:id>` | - | 204, empty body | 404 `Task not found.` |

Error body for every task-related error: `{"error": "<message>"}` with `Content-Type: application/json`. Unknown paths and wrong methods (for example `PATCH /tasks/1`) return Flask's default HTML 404 / 405. A non-integer id (`/tasks/abc`) does not match the `<int:task_id>` route and therefore also returns the default HTML 404.

### Field semantics on update (`PUT`)

| Field in body | Effect |
|---|---|
| `title` omitted or `null` | Title unchanged. |
| `title` present | Validated and replaced. |
| `deadline` omitted | Deadline unchanged. |
| `deadline` present as `null` or `""` | Deadline cleared. |
| `deadline` present as `"YYYY-MM-DD"` | Deadline replaced. |
| `completed` omitted or `null` | Unchanged. |
| `completed` `true` / `false` | Replaced. |
| Body `{}` | 200 and nothing changes. |
| Body is not a JSON object (array, string, invalid JSON, wrong content type) | 400 `Invalid JSON request.` |

The UI relies on this: the completed checkbox sends only `completed`, and the edit form always sends `title` and `deadline`.

## 3. Request handling sequence per endpoint

### `POST /tasks` (routes.create_task, then TaskService.create_task)

1. `request.get_json(silent=True)`; if the result is not a dict or has no `"title"` key -> 400 `Title is required.`
2. `format_date(data.get("deadline"))` -> may raise `ValidationError`.
3. `service.create_task(title=data["title"], deadline=..., completed=data.get("completed", False))`.
4. In the service: `validate_title`, then `validate_completed`, then open a session, `add`, `commit`, `refresh`, return the task.
5. `ValidationError` -> 400 JSON. Success -> 201 and `task.to_dict()`.

### `PUT /tasks/<id>` (routes.update_task, then TaskService.update_task)

1. Body must be a dict, otherwise 400 `Invalid JSON request.`
2. `format_date(data.get("deadline"))` runs **before** the task is looked up.
3. `service.update_task(id, title=data.get("title"), deadline=..., completed=data.get("completed"), update_deadline="deadline" in data)`.
4. In the service, in this order: load task (`TaskNotFoundError` if missing) -> title (if not `None`) -> deadline (if `update_deadline`) -> completed (if not `None`) -> `commit`.
5. If any validation raises, the exception leaves before `commit` and the session is closed in `finally`, so nothing is saved.

### `GET`, `DELETE` by id

`TaskService.get_task` / `delete_task` load by primary key, raise `TaskNotFoundError` if missing, and the route returns the JSON 404 from `not_found()`.

## 4. Validation rules

### 4.1 Rules by field

| Field | Rule | Where | Error message |
|---|---|---|---|
| `title` (create) | key must exist in the JSON object | `routes.create_task` | `Title is required.` |
| `title` | must be a string | `validate_title` | `Title must be a string.` |
| `title` | after `strip()`, must not be empty | `validate_title` | `Title is required.` |
| `title` | after `strip()`, length <= 100 (`MAX_TITLE_LENGTH`) | `validate_title` | `Title must not exceed 100 characters.` |
| `title` | stored value is the stripped string | `validate_title` | - |
| `deadline` | `None` or `""` means "no deadline" | `format_date` | - |
| `deadline` | any other non-string value (number, boolean, list, object, including `0` and `false`) | `format_date` | `Deadline must be a string in YYYY-MM-DD format.` |
| `deadline` | string must parse with `%Y-%m-%d` (so `2026-02-30`, `20-12-2026`, `tomorrow` fail) | `format_date` | `Invalid date format for deadline; expected YYYY-MM-DD` |
| `completed` | must be a real boolean (`isinstance(x, bool)`); `1`, `0`, `"yes"` and (on create) `null` are rejected | `validate_completed` | `Completed must be true or false.` |
| request body | must be a JSON object | both write routes | `Title is required.` (create), `Invalid JSON request.` (update) |

### 4.2 Evaluation order and status codes

| Endpoint | Order of checks | Status on failure |
|---|---|---|
| `POST /tasks` | body shape -> deadline -> title -> completed | 400 |
| `PUT /tasks/<id>` | body shape -> deadline -> task exists -> title -> completed | 400, or 404 if the task is missing and the deadline was valid |

### 4.3 Client-side checks (convenience only)

- Add-task title input has `required` and `maxlength="100"`; the edit title input has `required` and `maxlength="100"`.
- The browser's `required` check only runs on the add-task form (its button submits a form). The edit form's buttons are `type="button"`, so an empty edit title is sent to the server and rejected there.
- Because of `maxlength`, typing more than 100 characters in the browser is truncated; the server rule still applies to API clients.

## 5. Database design

### 5.1 Schema

```mermaid
erDiagram
    TASKS {
        INTEGER id PK "auto-assigned primary key"
        VARCHAR title "NOT NULL"
        DATE deadline "nullable"
        BOOLEAN completed "nullable column, Python default False"
    }
```

DDL as created by `Base.metadata.create_all` (read from an existing `tasks.db`):

```sql
CREATE TABLE tasks (
    id INTEGER NOT NULL,
    title VARCHAR NOT NULL,
    deadline DATE,
    completed BOOLEAN,
    PRIMARY KEY (id)
);
```

### 5.2 Mapping and constraints

| Item | Detail |
|---|---|
| ORM base | `class Base(DeclarativeBase)` (SQLAlchemy 2.0 style) |
| Model | `Task`, `__tablename__ = "tasks"`, columns declared with `Column(...)` |
| `title` length | `String` without a length; the 100-character limit exists only in `validate_title`, not in the database |
| `completed` default | `default=False` is applied by SQLAlchemy when inserting; the column itself is nullable |
| Indexes | only the primary key |
| Foreign keys, unique constraints | none (duplicate titles are allowed) |
| Serialisation | `Task.to_dict()` returns `id`, `title`, `deadline` (`isoformat()` or `None`), `completed` |

### 5.3 Engine and session management

| Setting | Value |
|---|---|
| URL | `os.environ.get("DATABASE_URL", "sqlite:///tasks.db")` (relative path -> current working directory) |
| Engine | `create_engine(DATABASE_URL, echo=False, future=True)` |
| Session factory | `sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, future=True)` |
| Session scope | one session per `TaskService` method call, closed in `finally` |
| Detached objects | `expire_on_commit=False` lets the routes read `to_dict()` after the session is closed |
| Table creation | `init_db()` -> `create_all`, called when `routes.py` is first imported; existing tables are not altered |

## 6. Front-end design (`static/index.html`)

### 6.1 Element identifiers

| id | Element | Purpose |
|---|---|---|
| `task-error` | alert `div` (hidden by class `d-none`) | server error from creating a task |
| `edit-form-container` | card `div` (hidden by default) | the inline edit form |
| `edit-task-title` | text input, `maxlength=100`, `required` | title being edited |
| `edit-task-deadline` | date input | deadline being edited (empty = clear) |
| `edit-task-error` | alert `div` | error from saving an edit |
| `save-edit-btn`, `cancel-edit-btn` | buttons | "Save Changes", "Cancel" |
| `new-task-form` | `form` | add-task form |
| `task-title` | text input, `maxlength=100`, `required` | new task title |
| `task-deadline` | date input | new task deadline (optional) |
| `tasks-list` | `div` | container filled by `loadTasks()` |

### 6.2 Script functions and state

| Name | Behaviour |
|---|---|
| `apiUrl` | constant `"/tasks"` |
| `editingTaskId` | module-level variable; `null` when the edit form is closed |
| `loadTasks()` | `GET /tasks`, clears `#tasks-list`, builds the local `YYYY-MM-DD` string for today, renders each task (checkbox, title, optional deadline label, Edit and Delete buttons) |
| submit handler on `#new-task-form` | `POST /tasks` with `{title, deadline: value or null}`; on error shows `data.error` in `#task-error`; on success clears the inputs and reloads |
| `toggleComplete(id, completed)` | `PUT /tasks/{id}` with `{completed}`, then `loadTasks()`; the response is not checked |
| `deleteTask(id)` | `DELETE /tasks/{id}`, then `loadTasks()`; the response is not checked |
| `editTask(id, title, deadline)` | sets `editingTaskId`, fills the edit fields, clears and hides the edit error, shows the form |
| click handler on `#save-edit-btn` | `PUT /tasks/{editingTaskId}` with `{title, deadline: value or null}`; on error shows `data.error` in `#edit-task-error` and keeps the form open; on success hides the form, resets `editingTaskId`, reloads |
| click handler on `#cancel-edit-btn` | hides the form and its error, resets `editingTaskId` |
| `DOMContentLoaded` | calls `loadTasks()` |

### 6.3 Rendering rules

- A completed task gets the CSS class `completed` (title struck through, grey).
- If `task.deadline` is set, a label `Deadline: <YYYY-MM-DD>` is shown under the title.
- If the task is not completed and `task.deadline < todayString`, the label gets the class `overdue-label` (red, bold) and the text ` - OVERDUE` is appended.
- Task titles are inserted with `textContent` (not as HTML).
- If a request fails at the network level or the response is not JSON, the add and edit handlers show `Unable to connect to the server.`

## 7. Tests mapped to the design (Implemented)

| Layer | File | What it covers |
|---|---|---|
| API | `test_routes.py` | create/read/update/delete, title validation, deadline clear and preserve |
| API | `test_api_validation.py` | invalid and non-string deadlines, invalid `completed`, JSON 404 bodies |
| UI | `tests/ui/test_task_manager_ui.py` | create, title limits, edit form, deadlines, overdue indicators (22 browser tests) |
| Specification | `tests/features/*.feature` | Gherkin scenarios for stories 79312, 79313, 79314; documentation only |

## 8. Observed behaviours worth knowing

These are facts about the current code, listed so the design is not assumed to be stricter than it is:

1. `GET /tasks` has no `ORDER BY`; order is whatever the database returns.
2. `PUT {"title": null}` is accepted and leaves the title unchanged (`None` means "not provided").
3. On `PUT`, a bad deadline returns 400 even if the task id does not exist, because the deadline is parsed before the lookup.
4. `PUT` with `{}` returns 200 with the unchanged task.
5. `validate_title` counts Python characters after trimming; internal whitespace is kept.
6. The DB path `tasks.db` depends on the directory the app is started from.
7. `init_db()` runs as an import side effect of `routes.py`.
8. Adding or changing columns in `models.py` will not alter an existing `tasks.db`.
9. The Delete button has no confirmation, and the toggle/delete handlers ignore error responses.
10. The edit form is an inline panel that opens above the add-task form, and the page does not scroll to it.

## 9. Assumptions

- **Assumption:** one running instance and a trusted user; the code contains no authentication or concurrency control.
- **Assumption:** the browser's local date is the correct reference for "today" when judging overdue tasks.
