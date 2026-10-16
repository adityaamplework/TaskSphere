"""REST API routes for managing TaskSphere tasks."""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from src.api.schemas.api_models import TaskListResponse, TaskResponse
from src.services.task_service import TaskService

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])
_task_service = TaskService()


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    status: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    assigned_to: Optional[str] = Query(default=None),
):
    """List tasks with optional status, priority, and assignee filters."""
    tasks = _task_service.list_tasks(
        status=status,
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
