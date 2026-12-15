# Task Manager Code Review Findings

- **Review date:** 15 December 2026
- **Branch reviewed:** `feature/task-manager-capstone` (HEAD `be0acc8`)
- **Reviewer role:** Senior Python/Flask code reviewer
- **Nature of this document:** This was a **review only**. No application files were modified. The only file added is this document.

## 1. Scope and methodology

**Scope:** every tracked file in the repository:

- Backend: `app.py`, `routes.py`, `services.py`, `models.py`, `database.py`
- Frontend: `static/index.html`
- Tests: `conftest.py`, `test_routes.py`, `test_api_validation.py`, `tests/ui/*`, and the Gherkin files in `tests/features/*`
- Build and dependencies: `build.py`, `requirements.txt`, `requirements-ui-test.txt`, `.gitignore`
- Documentation: `README.md` and `docs/*`

**Review areas:** code quality and maintainability, security and input validation, API error handling, database handling, frontend correctness, test coverage and missing cases, build and deployment readiness.

**Methodology:**

1. Read every source, test, build and documentation file in full.
2. Ran the test suite in a throwaway Python 3.12 virtual environment created outside the repository (Flask 2.2.2, Werkzeug 2.2.2, SQLAlchemy 2.1.10, pytest 7.3.1, pytest-playwright 0.10.0). It was deleted afterwards.
3. Probed edge cases through the Flask test client with a temporary SQLite database (oversized ids, malformed JSON, wrong content type, odd dates and titles, large bodies, unknown routes and methods).
4. Reproduced the startup failure on the repository's own Python 3.14 `venv`.
5. Used grep to confirm test gaps (no list-endpoint test, no UI delete test).

Every finding below is based on the actual code or on observed behaviour. Line numbers refer to the repository as reviewed.

## 2. Test results

| Suite | Command (Python 3.12) | Result |
| --- | --- | --- |
| API tests (`test_routes.py`, `test_api_validation.py`) | `pytest test_routes.py test_api_validation.py` | **29 passed** |
| UI tests (Playwright, `tests/ui`) | `pytest tests/ui` | **22 passed** |

Both runs showed only `ast.Str` deprecation warnings from Werkzeug 2.2.2.

On the repository's own Python 3.14.11 `venv`, collection fails and `create_app()` crashes (see C1).

## 3. Findings

### Critical

**C1. The app does not start on Python 3.14, the Python in the repo's own `venv`.**
- **Files:** `requirements.txt:1-2`, `app.py:5`, `README.md:51`
- **Problem:** Flask 2.2.2 and Werkzeug 2.2.2 use `ast.Str`, which Python 3.14 removed. On 3.14, `create_app()` fails at `app.py:5` with `AttributeError: module 'ast' has no attribute 'Str'`. `pytest` and `python build.py` also fail. The README says "Python 3.8+ to run the app" and warns only about the tests.
- **Fix:** Upgrade to Flask 3.x, Werkzeug 3.x and a current pytest. Otherwise state a supported range (for example 3.8-3.12) and make `build.py` check the Python version first.
- **Note:** Flask and Werkzeug 2.2.2 are old enough that they probably have published security advisories. No audit was run, so run `pip-audit` before release.

**C2. The shipped run command is the Flask debug server.**
- **Files:** `app.py:17`, `README.md:91`, `README.md:236-251`
- **Problem:** `app.run(debug=True)` is the documented way to run the packaged ZIP. If the host is ever changed from the default 127.0.0.1, the Werkzeug debugger is a remote code execution risk, protected only by a PIN. The README notes debug mode at line 91 but still presents it as the run path for the ZIP.
- **Fix:** Read debug from an environment variable that defaults to off. Add a WSGI server (waitress or gunicorn) and a `wsgi.py` entry point, and document that as the deployment path.

### Major

**M1. Errors are not always JSON, and an oversized id causes an HTML 500.**
- **Files:** `routes.py:51,93,117`, `services.py:54`, `app.py:4-13`, `README.md:124,136`
- **Problem:** `GET /tasks/99999999999999999999` returns an HTML 500 (`OverflowError: Python int too large to convert to SQLite INTEGER`), because the `<int:task_id>` routes pass the value straight to `session.get`. There are no `errorhandler`s, so any DB error (for example `OperationalError`) also gives an HTML 500, and 404/405 return Flask's default HTML. `README.md:124` says all errors are JSON, and line 136 partly contradicts that.
- **Fix:** Register handlers for `HTTPException` and `Exception` that return `{"error": ...}`. Log the exception, and validate or clamp the id range.

**M2. The frontend swallows errors.**
- **File:** `static/index.html:192-194, 303, 316-319, 324-341, 392, 408-412`
- **Problem:**
  - `toggleComplete` and `deleteTask` (324-341) never check `res.ok` and never catch network errors, so failures are silent.
  - `loadTasks` (192-194) has no `try/catch` or `res.ok` check. A failed fetch gives an unhandled rejection and a stale list.
  - The create and save handlers call `res.json()` before checking `res.ok` (303, 392). An HTML 500 then throws, and the user sees "Unable to connect to the server" (316-319, 408-412), which is wrong.
- **Fix:** Check `res.ok` before parsing. Show errors for toggle, delete and load. Handle non-JSON responses separately from network failures.

**M3. The UI depends on the CDN.**
- **Files:** `static/index.html:9-16,184`, `tests/ui/conftest.py:16`
- **Problem:** Bootstrap CSS and JS load from jsDelivr with no `integrity` or `crossorigin` attributes, which is a supply-chain risk. `d-none` comes from Bootstrap, so if the CDN is blocked the error alerts and edit form (`index.html:94,99,121`) are always visible. The test fixture works around exactly this.
- **Fix:** Add SRI hashes, or vendor Bootstrap into `static/`. Define a small local `.d-none` rule either way.

**M4. Configuration and side effects happen at import time.**
- **Files:** `routes.py:14,20`, `database.py:8-16`, `conftest.py:5-8`
- **Problem:**
  - `routes.py:14` calls `init_db()` on import, and `routes.py:20` builds a module-level service.
  - `database.py` builds the engine at import from `DATABASE_URL`, so `create_app()` cannot take configuration. Tests need the `conftest.py` environment hack to run before any import.
  - `sqlite:///tasks.db` (`database.py:8`) is relative to the working directory, not the app folder. Running the unzipped app from another directory creates a different DB. Importing `app` also creates `tasks.db` as a side effect.
- **Fix:** Have `create_app(config)` own the engine and `init_db`, and resolve the default DB path from `__file__`.

**M5. Runtime and dev dependencies are mixed, and versions are loose.**
- **Files:** `requirements.txt:3-4`, `build.py:23`, `README.md:16`
- **Problem:** `pytest==7.3.1` is in `requirements.txt` and is shipped in the ZIP. SQLAlchemy is a range (`>=2.0,<3.0`), and the review install resolved to 2.1.10 while the README says 2.0.x.
- **Fix:** Split into `requirements.txt` (runtime) and `requirements-dev.txt`, and pin or lock the versions.

**M6. There are no authentication or request-size controls.**
- **Files:** `app.py:5`, `docs/LLD.md:266`
- **Problem:** Authentication is a documented assumption, so the app is safe only on a trusted localhost. `MAX_CONTENT_LENGTH` is not set, and a 5 MB title was fully parsed before being rejected.
- **Mitigating factor:** Cross-site CSRF is effectively blocked. `get_json(silent=True)` rejects non-JSON content types (a `text/plain` POST returned 400), and no CORS headers are sent.
- **Fix:** Set `MAX_CONTENT_LENGTH`. Add authentication before any deployment beyond localhost.

**M7. Test coverage has gaps.**
- **Files:** `test_routes.py`, `test_api_validation.py`, `tests/ui/test_task_manager_ui.py`, `tests/features/*`, `README.md:220`
- **Problem:**
  - `GET /tasks` (list) has no direct API test (confirmed by grep).
  - The UI tests never click Delete or uncheck a task (confirmed by grep).
  - Missing API cases: a non-dict body on create or PUT, `PUT {}`, `title: null` on PUT, `completed: true` on create, an impossible date such as `2026-02-30`, an oversized id (the M1 bug), DB failure paths, and the HTML 404/405 behaviour.
  - The Gherkin `.feature` files are not executed, so they can drift from the code.
  - There is no CI configuration in the repository.
- **Fix:** Add the missing tests. Consider pytest-bdd for the feature files, and add a CI workflow that runs the tests on a supported Python version.

### Minor

- **`routes.py:75-78`:** malformed JSON or a wrong content type returns "Title is required." Return a clear "Request body must be valid JSON" with 400 or 415. The update route already says "Invalid JSON request." (line 98).
- **`routes.py:101` vs `103`:** the date is validated before the task is looked up. `PUT /tasks/777` with a bad date returns 400 instead of 404 (confirmed).
- **`services.py:30`:** the message hardcodes "100" instead of using `MAX_TITLE_LENGTH`.
- **Title and date validation:** zero-width characters and newlines are accepted (`"\u200b"` and `"a\nb"` were both created with 201). `strptime` accepts the non-canonical `2026-1-5`, although `README.md:119` specifies `YYYY-MM-DD`.
- **`services.py:47`:** `GET /tasks` has no `order_by`, so the order is undefined, and there is no pagination.
- **`models.py:12,14`:** `completed` is nullable and `title` has no length limit at the DB level. The model uses legacy `Column` rather than `Mapped[...]`, and there is no migration tooling.
- **`database.py:14,21,23`:** `future=True` and `autocommit=False` are redundant in SQLAlchemy 2.x.
- **Accessibility (`index.html`):** the edit title input (102-108) has no label, and the new-task input (146-153) has only a placeholder. The Edit and Delete buttons (257-268) do not say which task they affect. The edit panel is not a `<form>`, so Enter does not submit and `required` (line 107) does nothing.
- **Frontend behaviour (`index.html`):** deleting a task that is open in the edit form leaves the form open (335-341). Save (364-413) can be double-submitted.
- **Style:** `routes.py:103-109` is indented inconsistently, and `services.py:75` puts the whole signature on one line. `deadline: date = None` should be `Optional[date]`. `format_date` (`routes.py:23`) actually parses a date, so the name is misleading. There is trailing whitespace at `app.py:11` and `test_routes.py:119`, and `test_routes.py:3` has an unused `init_db` import.
- **Tests:** the identical `client` fixture is duplicated in `test_routes.py:6-15` and `test_api_validation.py:7-15`. Move it to `conftest.py`.
- **`build.py`:** it runs `pytest` with whatever Python launched it, and does not check that Chromium is installed. It adds no version stamp or checksum. There is no `LICENSE` file in the repository although `README.md:263` claims MIT.

## 4. Positive observations

- Routes, services, models and database code are cleanly separated, and the docs (README, HLD, LLD, architecture) are unusually honest about limitations.
- Rendering is XSS-safe: titles and deadlines use `textContent` (`index.html:227,240`), and the `innerHTML` uses are static strings.
- The ORM prevents SQL injection, and sessions are always closed in `finally`.
- Updates are atomic. A failed validation never persists a partial change, and the tests check this.
- Validation is strict. `completed` must be a real boolean, so `1` is rejected, and non-string deadlines are rejected (`services.py:35-38`, `routes.py:26-27`).
- `update_deadline="deadline" in data` correctly separates "omitted" from "clear", and both cases are tested.
- 404 responses for tasks are JSON, and the tests assert the exact body.
- Tests are isolated: `conftest.py` redirects to a temporary DB so `tasks.db` is never touched. The UI tests use a fixed clock, stub the CDN and fail on unexpected dialogs, so they are deterministic.
- `build.py` uses an allowlist plus a forbidden-pattern check, aborts on test failure and lists the ZIP contents.

## 5. Final verdict

**Approve with changes.** The app is good for a capstone or localhost demo but not production-ready. The layering, validation, XSS safety and test discipline are solid.

Before release:

1. Fix C1 (Python 3.14 startup and dependency versions) and C2 (debug server and no WSGI path).
2. Fix M1 (consistent JSON error handling), M2 (frontend error handling) and M3 (CDN dependency).
3. Close the M7 test gaps, then address M4-M6 and the Minor items.

## 6. Review-only statement

This document records a **review only**. No application, test, build, configuration or documentation files were modified during the review, and no issues were fixed. The temporary Python 3.12 environment and probe database used for verification were created outside the repository and deleted. The only change to the repository is the addition of this file.
