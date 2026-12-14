import pytest
from app import create_app
from database import init_db, engine
from models import Base

@pytest.fixture(autouse=True)
def client():
    # Recreate schema for each test run
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_create_and_get_task(client):
    # Create
    res = client.post('/tasks', json={'title': 'Test Task'})
    assert res.status_code == 201
    data = res.get_json()
    assert data['title'] == 'Test Task'
    # Read back
    res2 = client.get(f"/tasks/{data['id']}")
    assert res2.status_code == 200
    assert res2.get_json() == data

def test_update_task(client):
    res = client.post('/tasks', json={'title': 'Old'})
    task = res.get_json()
    res2 = client.put(f"/tasks/{task['id']}", json={'title': 'New', 'completed': True})
    assert res2.status_code == 200
    updated = res2.get_json()
    assert updated['title'] == 'New'
    assert updated['completed'] == True

def test_delete_task(client):
    res = client.post('/tasks', json={'title': 'ToDelete'})
    task = res.get_json()
    res2 = client.delete(f"/tasks/{task['id']}")
    assert res2.status_code == 204
    # Ensure it’s gone
    res3 = client.get(f"/tasks/{task['id']}")
    assert res3.status_code == 404


def test_create_task_trims_title(client):
    res = client.post('/tasks', json={'title': '  Learn Python  '})
    assert res.status_code == 201
    assert res.get_json()['title'] == 'Learn Python'


def test_create_task_accepts_100_characters(client):
    title = 'A' * 100
    res = client.post('/tasks', json={'title': title})
    assert res.status_code == 201
    assert res.get_json()['title'] == title


def test_create_task_rejects_101_characters(client):
    title = 'A' * 101
    res = client.post('/tasks', json={'title': title})
    assert res.status_code == 400
    assert 'error' in res.get_json()


def test_create_task_rejects_empty_title(client):
    res = client.post('/tasks', json={'title': ''})
    assert res.status_code == 400


def test_create_task_rejects_whitespace_title(client):
    res = client.post('/tasks', json={'title': '   \t  '})
    assert res.status_code == 400


def test_update_task_rejects_invalid_title_without_changing_original(client):
    created = client.post('/tasks', json={'title': 'Original Task'})
    task_id = created.get_json()['id']

    res = client.put(
        f'/tasks/{task_id}',
        json={'title': 'A' * 101}
    )
    assert res.status_code == 400

    check = client.get(f'/tasks/{task_id}')
    assert check.get_json()['title'] == 'Original Task'

def test_update_task_can_clear_deadline(client):
    created = client.post(
        '/tasks',
        json={'title': 'Deadline Task', 'deadline': '2026-12-20'}
    )
    task_id = created.get_json()['id']

    res = client.put(
        f'/tasks/{task_id}',
        json={'deadline': None}
    )

    assert res.status_code == 200
    assert res.get_json()['deadline'] is None


def test_update_task_preserves_deadline_when_not_provided(client):
    created = client.post(
        '/tasks',
        json={'title': 'Deadline Task', 'deadline': '2026-12-20'}
    )
    task_id = created.get_json()['id']

    res = client.put(
        f'/tasks/{task_id}',
        json={'completed': True}
    )

    assert res.status_code == 200
    assert res.get_json()['deadline'] == '2026-12-20'    
