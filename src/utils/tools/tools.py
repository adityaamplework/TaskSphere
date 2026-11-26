"""
Tools for TaskSphere Conversational Agent

These tools represent real system actions that the agent can execute.
They are NOT chat - they are actual operations.
"""

import json
from typing import Optional, List
from langchain_core.tools import tool
from pydantic import BaseModel, Field
import os

# =============================================================================
# DATA PATH
# =============================================================================

from src.services.employee_service import EmployeeService
from src.services.task_service import TaskService

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.dirname(__file__)))), "data")


def _get_employee_service() -> EmployeeService:
    return EmployeeService(DATA_DIR)


def _get_task_service() -> TaskService:
    return TaskService(DATA_DIR)


def _load_employees() -> List[dict]:
    """Load employees from JSON file."""
    return _get_employee_service().load_employees()


def _load_tasks() -> List[dict]:
    """Load tasks from JSON file."""
    return _get_task_service().load_tasks()


def _save_tasks(tasks: List[dict]) -> None:
    """Save tasks to JSON file."""
    _get_task_service().save_tasks(tasks)


# =============================================================================
# EMPLOYEE TOOLS
# =============================================================================

@tool
def get_all_employees() -> str:
    """
    Fetch all employees from the database.
    Returns a list of all employees with their details.
    """
    employees = _load_employees()
    if not employees:
        return json.dumps({"error": "No employees found", "employees": []})
    return json.dumps({"employees": employees, "count": len(employees)})


@tool
def get_employee_by_id(employee_id: str) -> str:
    """
    Get detailed information about a specific employee.

    Args:
        employee_id: The unique identifier of the employee
    """
    employees = _load_employees()
    for emp in employees:
        if emp.get("id") == employee_id:
            return json.dumps({"employee": emp, "found": True})
    return json.dumps({"error": f"Employee with ID {employee_id} not found", "found": False})


@tool
def get_employee_by_name(employee_name: str) -> str:
    """
    Get information about an employee by their name.

    Args:
        employee_name: The name of the employee (partial match supported)
    """
    employees = _load_employees()
    name_lower = employee_name.lower()
    matches = [emp for emp in employees if name_lower in emp.get(
        "name", "").lower()]

    if not matches:
        return json.dumps({"error": f"No employee found matching '{employee_name}'", "found": False})

    if len(matches) == 1:
        return json.dumps({"employee": matches[0], "found": True})

    return json.dumps({
        "message": f"Multiple employees found matching '{employee_name}'",
        "employees": matches,
        "found": True
    })


@tool
def find_best_employee_for_task(task_name: str, required_skills: Optional[List[str]] = None) -> str:
    """
    Find the best employee for a given task based on skills and workload.

    Args:
        task_name: Name of the task to find an employee for
        required_skills: Optional list of skills required for the task
    """
    employees = _load_employees()
    if not employees:
        return json.dumps({"error": "No employees available", "found": False})

    # Score each employee via EmployeeService (includes availability & keyword matching)
    scored_employees = _get_employee_service().recommend_for_task(
        task_name=task_name,
        required_skills=required_skills,
    )

    best_match = scored_employees[0]
    alternatives = scored_employees[1:3] if len(scored_employees) > 1 else []

    return json.dumps({
        "recommended": best_match,
        "recommendation_reason": f"{best_match['name']} has a workload of {best_match.get('workload', 0)}% and matching skills for the task.",
        "alternatives": alternatives,
        "found": True
    })


# =============================================================================
# TASK TOOLS
# =============================================================================

@tool
def assign_task_to_employee(task_name: str, employee_id: str, employee_name: str, priority: str = "medium") -> str:
    """
    Assign a task to an employee.

    Args:
        task_name: Name of the task to assign
        employee_id: ID of the employee to assign to
        employee_name: Name of the employee (for confirmation)
        priority: Priority level (low, medium, high)
    """
    import uuid
    from datetime import datetime

    tasks = _load_tasks()

    new_task = {
        "id": str(uuid.uuid4())[:8],
        "name": task_name,
        "assigned_to": employee_id,
        "assigned_to_name": employee_name,
        "status": "assigned",
        "priority": priority,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }

    tasks.append(new_task)
    _save_tasks(tasks)

    # Update employee workload safely (clamped 0..100)
    _get_employee_service().adjust_workload(employee_id, 15)

    return json.dumps({
        "success": True,
        "message": f"Task '{task_name}' has been assigned to {employee_name}",
        "task": new_task
    })


@tool
def get_task_status(task_name: str) -> str:
    """
    Get the current status of a task.

    Args:
        task_name: Name of the task to check
    """
    tasks = _load_tasks()
    name_lower = task_name.lower()

    matches = [t for t in tasks if name_lower in t.get("name", "").lower()]

    if not matches:
        return json.dumps({"error": f"No task found matching '{task_name}'", "found": False})

    if len(matches) == 1:
        return json.dumps({"task": matches[0], "found": True})

    return json.dumps({
        "message": f"Multiple tasks found matching '{task_name}'",
        "tasks": matches,
        "found": True
    })


@tool
def update_task_status(task_name: str, new_status: str) -> str:
    """
    Update the status of a task.

    Args:
        task_name: Name of the task to update
        new_status: New status (pending, in_progress, review, completed, cancelled)
    """
    from datetime import datetime

    valid_statuses = ["pending", "assigned",
                      "in_progress", "review", "completed", "cancelled"]
    if new_status.lower() not in valid_statuses:
        return json.dumps({
            "error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
            "success": False
        })

    tasks = _load_tasks()
    name_lower = task_name.lower()

    for task in tasks:
        if name_lower in task.get("name", "").lower():
            old_status = task.get("status")
            task["status"] = new_status.lower()
            task["updated_at"] = datetime.now().isoformat()
            _save_tasks(tasks)
            if new_status.lower() in ("completed", "cancelled") and old_status not in ("completed", "cancelled"):
                emp_id = task.get("assigned_to")
                if emp_id:
                    _get_employee_service().adjust_workload(emp_id, -15)
            return json.dumps({
                "success": True,
                "message": f"Task '{task['name']}' status updated from '{old_status}' to '{new_status}'",
                "task": task
            })

    return json.dumps({"error": f"No task found matching '{task_name}'", "success": False})


@tool
def get_all_tasks(status_filter: Optional[str] = None) -> str:
    """
    Get all tasks, optionally filtered by status.

    Args:
        status_filter: Optional status to filter by
    """
    tasks = _load_tasks()

    if status_filter:
        tasks = [t for t in tasks if t.get(
            "status", "").lower() == status_filter.lower()]

    return json.dumps({
        "tasks": tasks,
        "count": len(tasks),
        "filtered_by": status_filter
    })


@tool
def search_tasks_by_assignee(assignee: str) -> str:
    """
    Search tasks assigned to a given employee ID or name.

    Args:
        assignee: Employee ID or partial name
    """
    matches = _get_task_service().list_tasks(assigned_to=assignee)
    return json.dumps({
        "assignee": assignee,
        "tasks": matches,
        "count": len(matches),
    })


# =============================================================================
# TOOL COLLECTION
# =============================================================================

@tool
def unassign_task(task_name: str) -> str:
    """
    Unassign a task from its current employee and revert status to pending.

    Args:
        task_name: Name of the task to unassign
    """
    from datetime import datetime

    tasks = _load_tasks()
    name_lower = task_name.lower()
    for task in tasks:
        if name_lower in task.get("name", "").lower():
            prev_emp_id = task.get("assigned_to")
            prev_emp_name = task.get("assigned_to_name")
            task["assigned_to"] = None
            task["assigned_to_name"] = None
            task["status"] = "pending"
            task["updated_at"] = datetime.now().isoformat()
            _save_tasks(tasks)
            if prev_emp_id:
                _get_employee_service().adjust_workload(prev_emp_id, -15)
            return json.dumps({
                "success": True,
                "message": f"Task '{task['name']}' unassigned from {prev_emp_name or 'employee'}",
                "task": task,
            })
    return json.dumps({"error": f"No task found matching '{task_name}'", "success": False})


# All available tools
ALL_TOOLS = [
    get_all_employees,
    get_employee_by_id,
    get_employee_by_name,
    find_best_employee_for_task,
    assign_task_to_employee,
    unassign_task,
    search_tasks_by_assignee,
    get_task_status,
    update_task_status,
    get_all_tasks
]

# Tool lookup by name
TOOLS_BY_NAME = {tool.name: tool for tool in ALL_TOOLS}
