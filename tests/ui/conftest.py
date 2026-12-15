import threading
from datetime import datetime

import pytest
from werkzeug.serving import make_server

from app import create_app
from database import engine
from models import Base

# Noon avoids the date flipping because of timezone offsets
FIXED_NOW = datetime(2026, 12, 15, 12, 0, 0)


def _stub_cdn(route):
    # d-none must work offline; the app's JS does not need Bootstrap JS
    if route.request.url.endswith(".css"):
        route.fulfill(status=200, content_type="text/css",
                      body=".d-none{display:none!important}")
    else:
        route.fulfill(status=200, content_type="application/javascript", body="")


@pytest.fixture(scope="session")
def live_server():
    server = make_server("127.0.0.1", 0, create_app(), threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture(scope="session")
def base_url(live_server):
    return live_server


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def page(page):
    page.clock.set_fixed_time(FIXED_NOW)
    page.route("https://cdn.jsdelivr.net/**", _stub_cdn)
    dialogs = []

    def on_dialog(dialog):
        dialogs.append(dialog.message)
        dialog.dismiss()

    page.on("dialog", on_dialog)
    yield page
    assert dialogs == [], f"Unexpected browser dialogs: {dialogs}"


@pytest.fixture
def create_task(page, base_url):
    def _create(title, deadline=None, completed=False):
        res = page.request.post(
            f"{base_url}/tasks",
            data={"title": title, "deadline": deadline, "completed": completed},
        )
        assert res.ok
        return res.json()
    return _create
