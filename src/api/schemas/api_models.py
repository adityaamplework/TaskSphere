"""Pydantic schemas for TaskSphere REST API endpoints."""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field

TaskStatus = Literal["pending", "assigned", "in_progress", "review", "completed", "cancelled"]
TaskPriority = Literal["low", "medium", "high", "urgent"]


class TaskCreateRequest(BaseModel):
    """Payload to create a new task."""
    name: str = Field(..., min_length=2, max_length=200)
    assigned_to: Optional[str] = Field(default=None)
    assigned_to_name: Optional[str] = Field(default=None)
    priority: TaskPriority = Field(default="medium")


class TaskUpdateRequest(BaseModel):
    """Payload to update an existing task."""
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assigned_to: Optional[str] = None
    assigned_to_name: Optional[str] = None


class TaskResponse(BaseModel):
    """Serialized task representation."""
    id: str
    name: str
    assigned_to: Optional[str] = None
    assigned_to_name: Optional[str] = None
    status: str
    priority: str
    created_at: str
    updated_at: str


class EmployeeResponse(BaseModel):
    """Serialized employee representation."""
    id: str
    name: str
    role: Optional[str] = None
    department: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    workload: int = 0
    performance_rating: float = 0.0
    availability: str = "available"
