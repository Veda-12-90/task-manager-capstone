
from database import SessionLocal
from models import Task
from datetime import date

MAX_TITLE_LENGTH = 100


class TaskNotFoundError(Exception):
    """Raised when a Task with given ID does not exist."""
    pass


class ValidationError(Exception):
    """Raised when task input is invalid."""
    pass


def validate_title(title: str) -> str:
    """Trim and validate a task title."""
    if not isinstance(title, str):
        raise ValidationError("Title must be a string.")

    title = title.strip()

    if not title:
        raise ValidationError("Title is required.")

    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError("Title must not exceed 100 characters.")

    return title


def validate_completed(completed):
    if not isinstance(completed, bool):
        raise ValidationError("Completed must be true or false.")
    return completed


class TaskService:
    """Business logic layer for task operations."""

    def get_all_tasks(self):
        session = SessionLocal()
        try:
            return session.query(Task).all()
        finally:
            session.close()

    def get_task(self, task_id: int):
        session = SessionLocal()
        try:
            task = session.get(Task, task_id)
            if task is None:
                raise TaskNotFoundError(f"No task with id {task_id}")
            return task
        finally:
            session.close()

    def create_task(self, title: str, deadline: date = None, completed: bool = False):
        title = validate_title(title)
        completed = validate_completed(completed)

        session = SessionLocal()
        try:
            task = Task(title=title, deadline=deadline, completed=completed)
            session.add(task)
            session.commit()
            session.refresh(task)
            return task
        finally:
            session.close()

    def update_task(self,task_id: int,title: str = None,deadline: date = None,completed: bool = None,update_deadline: bool = False,):
        session = SessionLocal()
        try:
            task = session.get(Task, task_id)
            if task is None:
                raise TaskNotFoundError(f"No task with id {task_id}")

            if title is not None:
                task.title = validate_title(title)

            if update_deadline:
                task.deadline = deadline

            if completed is not None:
                task.completed = validate_completed(completed)

            session.commit()
            return task
        finally:
            session.close()

    def delete_task(self, task_id: int):
        session = SessionLocal()
        try:
            task = session.get(Task, task_id)
            if task is None:
                raise TaskNotFoundError(f"No task with id {task_id}")
            session.delete(task)
            session.commit()
        finally:
            session.close()
