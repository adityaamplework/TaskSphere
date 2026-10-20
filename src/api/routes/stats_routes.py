"""Dashboard metrics endpoint for TaskSphere."""

from collections import Counter
from fastapi import APIRouter

from src.api.schemas.api_models import SystemStatsResponse
from src.services.employee_service import EmployeeService
from src.services.task_service import TaskService

router = APIRouter(prefix="/api/v1", tags=["stats"])
_task_service = TaskService()
_employee_service = EmployeeService()


@router.get("/stats", response_model=SystemStatsResponse)
async def get_system_stats():
    """Return aggregate task and employee workload metrics."""
    tasks = _task_service.load_tasks()
    employees = _employee_service.load_employees()
    status_counts = dict(Counter(t.get("status", "unknown") for t in tasks))
    avg_workload = (
        round(sum(e.get("workload", 0) for e in employees) / len(employees), 1)
        if employees
        else 0.0
    )
    return SystemStatsResponse(
        total_tasks=len(tasks),
        total_employees=len(employees),
        tasks_by_status=status_counts,
        average_workload=avg_workload,
    )
