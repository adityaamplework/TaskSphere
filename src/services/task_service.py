"""Task service layer for TaskSphere JSON persistence and querying."""

import json
import os
from typing import List, Optional

DEFAULT_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data"
)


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
            tasks = [t for t in tasks if t.get("status", "").lower() == status.lower()]
        if priority:
            tasks = [t for t in tasks if t.get("priority", "").lower() == priority.lower()]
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
