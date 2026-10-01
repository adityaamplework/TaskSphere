"""Employee service layer for TaskSphere JSON persistence and lookup."""

import json
import os
from typing import List, Optional

DEFAULT_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data"
)


class EmployeeService:
    """Service managing employee directory and workload metadata."""

    def __init__(self, data_dir: str = DEFAULT_DATA_DIR):
        self.data_dir = data_dir
        self.employees_file = os.path.join(data_dir, "employees.json")

    def load_employees(self) -> List[dict]:
        """Load employees safely from JSON storage."""
        if not os.path.exists(self.employees_file):
            return []
        try:
            with open(self.employees_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save_employees(self, employees: List[dict]) -> None:
        """Persist employees list to JSON storage."""
        os.makedirs(self.data_dir, exist_ok=True)
        with open(self.employees_file, "w", encoding="utf-8") as f:
            json.dump(employees, f, indent=2)

    def list_employees(
        self,
        department: Optional[str] = None,
        availability: Optional[str] = None,
        skill: Optional[str] = None,
    ) -> List[dict]:
        """Filter employees by department, availability, or skill."""
        employees = self.load_employees()
        if department:
            employees = [
                e for e in employees
                if e.get("department", "").lower() == department.lower()
            ]
        if availability:
            employees = [
                e for e in employees
                if e.get("availability", "").lower() == availability.lower()
            ]
        if skill:
            s_lower = skill.lower()
            employees = [
                e for e in employees
                if any(s_lower in sk.lower() for sk in e.get("skills", []))
            ]
        return employees

    def get_employee_by_id(self, employee_id: str) -> Optional[dict]:
        """Return an employee record by ID."""
        for emp in self.load_employees():
            if emp.get("id") == employee_id:
                return emp
        return None
