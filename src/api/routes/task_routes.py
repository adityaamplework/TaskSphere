"""REST API routes for managing TaskSphere tasks."""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status

from src.api.schemas.api_models import (
    TaskCreateRequest,
    TaskListResponse,
    TaskResponse,
    TaskUpdateRequest,
)
from src.services.employee_service import EmployeeService
from src.services.task_service import TaskService

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])
_task_service = TaskService()
_employee_service = EmployeeService()


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    status_filter: Optional[str] = Query(default=None, alias="status", max_length=32),
    priority: Optional[str] = Query(default=None, max_length=32),
    assigned_to: Optional[str] = Query(default=None, max_length=64),
):
    """List tasks with optional status, priority, and assignee filters."""
    tasks = _task_service.list_tasks(
        status=status_filter,
        priority=priority,
        assigned_to=assigned_to,
    )
    return TaskListResponse(tasks=tasks, total=len(tasks))


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """Retrieve a single task by ID."""
    task = _task_service.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    return task


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskCreateRequest):
    """Create a new task and optionally update assignee workload."""
    emp_name = payload.assigned_to_name
    if payload.assigned_to and not emp_name:
        emp = _employee_service.get_employee_by_id(payload.assigned_to)
        if not emp:
            raise HTTPException(
                status_code=404,
                detail=f"Employee '{payload.assigned_to}' not found",
            )
        emp_name = emp.get("name")

    task = _task_service.create_task(
        name=payload.name,
        assigned_to=payload.assigned_to,
        assigned_to_name=emp_name,
        priority=payload.priority,
    )
    if payload.assigned_to:
        _employee_service.adjust_workload(payload.assigned_to, 15)
    return task


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: str, payload: TaskUpdateRequest):
    """Update task status, priority, or assignee."""
    if all(v is None for v in (payload.status, payload.priority, payload.assigned_to, payload.assigned_to_name)):
        raise HTTPException(status_code=400, detail="Validation failed: provide at least one field to update")
    updated = _task_service.update_task(
        task_id=task_id,
        status=payload.status,
        priority=payload.priority,
        assigned_to=payload.assigned_to,
        assigned_to_name=payload.assigned_to_name,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    return updated


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """Delete a task by ID."""
    existing = _task_service.get_task_by_id(task_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    _task_service.delete_task(task_id)
    if existing.get("assigned_to") and existing.get("status") not in ("completed", "cancelled"):
        _employee_service.adjust_workload(existing["assigned_to"], -15)
    return {"success": True, "deleted_id": task_id}
