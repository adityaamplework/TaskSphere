"""Task service layer for TaskSphere JSON persistence and querying."""

import json
import os
import uuid
from datetime import datetime
from typing import List, Optional

DEFAULT_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data"
)

VALID_STATUSES = ("pending", "assigned", "in_progress", "review", "completed", "cancelled")
VALID_PRIORITIES = ("low", "medium", "high", "urgent")


class TaskService:
    """Service managing task records in JSON storage."""

    def __init__(self, data_dir: str = DEFAULT_DATA_DIR):
        self.data_dir = data_dir
        self.tasks_file = os.path.join(data_dir, "tasks.json")

    def load_tasks(self) -> List[dict]:
        """Load all tasks from JSON storage safely."""
        if not os.path.exists(self.tasks_file):
            return []
        try:
            with open(self.tasks_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save_tasks(self, tasks: List[dict]) -> None:
        """Persist task list to JSON storage."""
        os.makedirs(self.data_dir, exist_ok=True)
        with open(self.tasks_file, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=2)

    def list_tasks(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_to: Optional[str] = None,
    ) -> List[dict]:
        """Return tasks filtered by optional criteria."""
        tasks = self.load_tasks()
        if status:
            norm_status = status.strip().lower()
            tasks = [t for t in tasks if t.get("status", "").lower() == norm_status]
        if priority:
            norm_priority = priority.strip().lower()
            tasks = [t for t in tasks if t.get("priority", "").lower() == norm_priority]
        if assigned_to:
            q = assigned_to.lower()
            tasks = [
                t for t in tasks
                if t.get("assigned_to", "").lower() == q
                or q in t.get("assigned_to_name", "").lower()
            ]
        return tasks

    def get_task_by_id(self, task_id: str) -> Optional[dict]:
        """Find a task by exact ID."""
        for task in self.load_tasks():
            if task.get("id") == task_id:
                return task
        return None

    def create_task(
        self,
        name: str,
        assigned_to: Optional[str] = None,
        assigned_to_name: Optional[str] = None,
        priority: str = "medium",
        status: Optional[str] = None,
    ) -> dict:
        """Create and persist a new task record."""
        tasks = self.load_tasks()
        now = datetime.now().isoformat()
        resolved_status = status or ("assigned" if assigned_to else "pending")
        new_task = {
            "id": str(uuid.uuid4())[:8],
            "name": name.strip(),
            "assigned_to": assigned_to,
            "assigned_to_name": assigned_to_name,
            "status": resolved_status.lower(),
            "priority": priority.lower(),
            "created_at": now,
            "updated_at": now,
        }
        tasks.append(new_task)
        self.save_tasks(tasks)
        return new_task

    def update_task(
        self,
        task_id: str,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_to: Optional[str] = None,
        assigned_to_name: Optional[str] = None,
    ) -> Optional[dict]:
        """Update fields on an existing task by ID."""
        tasks = self.load_tasks()
        for task in tasks:
            if task.get("id") == task_id:
                if status is not None:
                    task["status"] = status.lower()
                if priority is not None:
                    task["priority"] = priority.lower()
                if assigned_to is not None:
                    task["assigned_to"] = assigned_to
                if assigned_to_name is not None:
                    task["assigned_to_name"] = assigned_to_name
                task["updated_at"] = datetime.now().isoformat()
                self.save_tasks(tasks)
                return task
        return None

    def delete_task(self, task_id: str) -> bool:
        """Delete a task by ID. Returns True if removed."""
        tasks = self.load_tasks()
        remaining = [t for t in tasks if t.get("id") != task_id]
        if len(remaining) == len(tasks):
            return False
        self.save_tasks(remaining)
        return True
