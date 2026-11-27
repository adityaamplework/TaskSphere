"""REST API routes for TaskSphere employees and recommendations."""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from src.api.schemas.api_models import (
    EmployeeListResponse,
    EmployeeResponse,
    RecommendationRequest,
)
from src.services.employee_service import EmployeeService

router = APIRouter(prefix="/api/v1/employees", tags=["employees"])
_employee_service = EmployeeService()


@router.get("", response_model=EmployeeListResponse)
async def list_employees(
    department: Optional[str] = Query(default=None, max_length=64),
    availability: Optional[str] = Query(default=None, max_length=32),
    skill: Optional[str] = Query(default=None, max_length=64),
):
    """List employees with optional department, availability, and skill filters."""
    employees = _employee_service.list_employees(
        department=department,
        availability=availability,
        skill=skill,
    )
    return EmployeeListResponse(employees=employees, total=len(employees))


@router.post("/recommend")
async def recommend_employee(payload: RecommendationRequest):
    """Recommend best-fit employees for a task based on skills and workload."""
    ranked = _employee_service.recommend_for_task(
        task_name=payload.task_name,
        required_skills=payload.required_skills,
    )
    if not ranked:
        raise HTTPException(status_code=404, detail="No employees available")
    return {
        "recommended": ranked[0],
        "alternatives": ranked[1:3],
        "total_evaluated": len(ranked),
    }


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(employee_id: str):
    """Get employee details by ID."""
    emp = _employee_service.get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail=f"Employee '{employee_id}' not found")
    return emp
