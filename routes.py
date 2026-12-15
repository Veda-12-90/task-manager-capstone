"""
routes.py

Defines RESTful API endpoints for managing tasks using Flask Blueprint.
Each route delegates to TaskService for business logic and handles HTTP errors.
"""

from flask import Blueprint, jsonify, request
from database import init_db
from services import TaskService, TaskNotFoundError, ValidationError
from datetime import datetime

# Initialize database tables (creates tasks table if not exists)
init_db()

# Create a Flask Blueprint for routes to keep app modular
bp = Blueprint("routes", __name__)

# Instantiate the service layer for task operations
service = TaskService()

# Helper function for formatting date value
def format_date(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValidationError("Deadline must be a string in YYYY-MM-DD format.")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Invalid date format for deadline; expected YYYY-MM-DD")


def not_found():
    return jsonify({"error": "Task not found."}), 404

@bp.route("/tasks", methods=["GET"])
def list_tasks():
    """
    GET /tasks

    Retrieve all tasks from the database.

    Returns:
        A JSON list of task dictionaries.
    """
    tasks = service.get_all_tasks()
    # Convert each Task model instance to a dict for JSON response
    return jsonify([t.to_dict() for t in tasks])

@bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    """
    GET /tasks/<task_id>

    Retrieve a single task by its ID.

    Args:
        task_id (int): The ID of the task to fetch.

    Returns:
        A JSON object of the task.

    Raises:
        404 Not Found: If the task does not exist.
    """
    try:
        task = service.get_task(task_id)
    except TaskNotFoundError:
        return not_found()
    return jsonify(task.to_dict())

@bp.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "title" not in data:
        return jsonify({"error": "Title is required."}), 400

    try:
        deadline = format_date(data.get("deadline"))
        task = service.create_task(
            title=data["title"],
            deadline=deadline,
            completed=data.get("completed", False),
        )
    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    return jsonify(task.to_dict()), 201


@bp.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON request."}), 400

    try:
        deadline = format_date(data.get("deadline"))

        task = service.update_task(
                task_id,
                title=data.get("title"),
                deadline=deadline,
                completed=data.get("completed"),
                update_deadline="deadline" in data,
             )
    except TaskNotFoundError:
        return not_found()
    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    return jsonify(task.to_dict())

@bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """
    DELETE /tasks/<task_id>

    Remove a task from the database by ID.

    Args:
        task_id (int): The ID of the task to delete.

    Returns:
        Empty body with HTTP 204 status code on success.

    Raises:
        404 Not Found: If the task does not exist.
    """
    try:
        service.delete_task(task_id)
    except TaskNotFoundError:
        return not_found()

    # No content in response body
    return "", 204
