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

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.dirname(__file__)))), "data")


def _load_employees() -> List[dict]:
    """Load employees from JSON file."""
    employees_file = os.path.join(DATA_DIR, "employees.json")
    if os.path.exists(employees_file):
        try:
            with open(employees_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
    return []


def _load_tasks() -> List[dict]:
    """Load tasks from JSON file."""
    tasks_file = os.path.join(DATA_DIR, "tasks.json")
    if os.path.exists(tasks_file):
        try:
            with open(tasks_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
    return []


def _save_tasks(tasks: List[dict]) -> None:
    """Save tasks to JSON file."""
    tasks_file = os.path.join(DATA_DIR, "tasks.json")
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(tasks_file, "w") as f:
        json.dump(tasks, f, indent=2)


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

    # Score each employee
    scored_employees = []
    for emp in employees:
        score = 100  # Base score

        # Deduct points for high workload
        workload = emp.get("workload", 50)
        score -= workload * 0.5

        # Add points for matching skills
        if required_skills:
            emp_skills = [s.lower() for s in emp.get("skills", [])]
            matching_skills = sum(
                1 for s in required_skills if s.lower() in emp_skills)
            score += matching_skills * 20

        # Add points for performance rating
        score += emp.get("performance_rating", 3) * 5

        scored_employees.append({
            **emp,
            "match_score": round(score, 1)
        })

    # Sort by score
    scored_employees.sort(key=lambda x: x["match_score"], reverse=True)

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

    # Update employee workload
    employees = _load_employees()
    for emp in employees:
        if emp["id"] == employee_id:
            emp["workload"] = min(100, emp.get("workload", 0) + 15)

    employees_file = os.path.join(DATA_DIR, "employees.json")
    with open(employees_file, "w") as f:
        json.dump(employees, f, indent=2)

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


# =============================================================================
# TOOL COLLECTION
# =============================================================================

# All available tools
ALL_TOOLS = [
    get_all_employees,
    get_employee_by_id,
    get_employee_by_name,
    find_best_employee_for_task,
    assign_task_to_employee,
    get_task_status,
    update_task_status,
    get_all_tasks
]

# Tool lookup by name
TOOLS_BY_NAME = {tool.name: tool for tool in ALL_TOOLS}
