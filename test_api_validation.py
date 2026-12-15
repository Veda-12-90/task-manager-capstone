import pytest
from app import create_app
from database import engine
from models import Base


@pytest.fixture(autouse=True)
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def create(client, **fields):
    res = client.post('/tasks', json={'title': 'Task', **fields})
    assert res.status_code == 201
    return res.get_json()


# ---- deadline format ----

def test_create_rejects_invalid_deadline_format_with_json_error(client):
    res = client.post('/tasks', json={'title': 'Task', 'deadline': '20-12-2026'})
    assert res.status_code == 400
    assert res.is_json
    assert 'YYYY-MM-DD' in res.get_json()['error']


def test_update_rejects_invalid_deadline_and_keeps_existing_one(client):
    task = create(client, deadline='2026-12-20')
    res = client.put(f"/tasks/{task['id']}", json={'deadline': 'not-a-date'})
    assert res.status_code == 400
    assert res.is_json
    assert client.get(f"/tasks/{task['id']}").get_json()['deadline'] == '2026-12-20'


@pytest.mark.parametrize('deadline', [123, True, 0, False, [], {}])
def test_create_rejects_non_string_deadline(client, deadline):
    res = client.post('/tasks', json={'title': 'Task', 'deadline': deadline})
    assert res.status_code == 400
    assert 'error' in res.get_json()


@pytest.mark.parametrize('deadline', [123, True, [], {}])
def test_update_rejects_non_string_deadline(client, deadline):
    task = create(client, deadline='2026-12-20')
    res = client.put(f"/tasks/{task['id']}", json={'deadline': deadline})
    assert res.status_code == 400
    assert client.get(f"/tasks/{task['id']}").get_json()['deadline'] == '2026-12-20'


# ---- completed ----

@pytest.mark.parametrize('completed', ['yes', 1, None])
def test_create_rejects_invalid_completed(client, completed):
    res = client.post('/tasks', json={'title': 'Task', 'completed': completed})
    assert res.status_code == 400
    assert 'error' in res.get_json()


@pytest.mark.parametrize('completed', ['yes', 1])
def test_update_rejects_invalid_completed_and_keeps_task_unchanged(client, completed):
    task = create(client)
    res = client.put(f"/tasks/{task['id']}", json={'completed': completed})
    assert res.status_code == 400
    assert client.get(f"/tasks/{task['id']}").get_json()['completed'] is False


# ---- 404 responses are JSON ----

def test_missing_task_returns_json_404_for_get_put_and_delete(client):
    for res in (
        client.get('/tasks/99999'),
        client.put('/tasks/99999', json={'title': 'Ghost'}),
        client.delete('/tasks/99999'),
    ):
        assert res.status_code == 404
        assert res.get_json() == {'error': 'Task not found.'}
