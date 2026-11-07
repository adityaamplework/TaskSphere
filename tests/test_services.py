import json
import os
import tempfile
import unittest

from src.services.task_service import TaskService
from src.services.employee_service import EmployeeService


class TestTaskService(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.service = TaskService(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_create_filter_update_delete_lifecycle(self):
        t1 = self.service.create_task("Setup CI pipeline", priority="high")
        t2 = self.service.create_task(
            "Build auth middleware",
            assigned_to="emp_001",
            assigned_to_name="Rahul",
            priority="medium",
        )
        self.assertEqual(t1["status"], "pending")
        self.assertEqual(t2["status"], "assigned")

        high_tasks = self.service.list_tasks(priority="high")
        self.assertEqual(len(high_tasks), 1)
        self.assertEqual(high_tasks[0]["id"], t1["id"])

        updated = self.service.update_task(t1["id"], status="in_progress")
        self.assertEqual(updated["status"], "in_progress")

        self.assertTrue(self.service.delete_task(t1["id"]))
        self.assertIsNone(self.service.get_task_by_id(t1["id"]))
        self.assertFalse(self.service.delete_task("nonexistent"))


if __name__ == "__main__":
    unittest.main()
