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

    def adjust_workload(self, employee_id: str, delta: int) -> Optional[dict]:
        """Adjust an employee's workload clamped between 0 and 100."""
        employees = self.load_employees()
        for emp in employees:
            if emp.get("id") == employee_id:
                current = int(emp.get("workload", 0))
                new_val = max(0, min(100, current + delta))
                emp["workload"] = new_val
                emp["availability"] = "busy" if new_val >= 85 else "available"
                self.save_employees(employees)
                return emp
        return None

    def recommend_for_task(
        self, task_name: str, required_skills: Optional[List[str]] = None
    ) -> List[dict]:
        """Score and rank employees based on skills, workload, availability, and rating."""
        employees = self.load_employees()
        keywords = [w.lower() for w in task_name.split() if len(w) > 2]
        scored = []
        for emp in employees:
            score = 100.0
            workload = emp.get("workload", 50)
            score -= workload * 0.5
            if emp.get("availability", "available").lower() != "available":
                score -= 25.0

            emp_skills = [s.lower() for s in emp.get("skills", [])]
            if required_skills:
                matches = sum(1 for s in required_skills if s.lower() in emp_skills)
                score += matches * 20.0
            elif keywords:
                matches = sum(1 for kw in keywords if any(kw in sk for sk in emp_skills))
                score += matches * 10.0

            score += emp.get("performance_rating", 3.0) * 5.0
            scored.append({**emp, "match_score": round(score, 1)})

        scored.sort(key=lambda x: x["match_score"], reverse=True)
        return scored
