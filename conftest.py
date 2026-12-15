import os
import tempfile
from pathlib import Path

# Must run before any application module imports database.py, so tests
# never touch the real tasks.db.
_tmp_dir = tempfile.TemporaryDirectory(prefix="task_manager_tests_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir.name, 'test_tasks.db').as_posix()}"


def pytest_sessionfinish(session, exitstatus):
    from database import engine

    engine.dispose()
    _tmp_dir.cleanup()
