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


class TestEmployeeService(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.service = EmployeeService(self.tmp.name)
        self.service.save_employees([
            {
                "id": "e1",
                "name": "Dev One",
                "department": "Engineering",
                "skills": ["Python", "LangGraph"],
                "workload": 90,
                "availability": "busy",
                "performance_rating": 4.9,
            },
            {
                "id": "e2",
                "name": "Dev Two",
                "department": "Engineering",
                "skills": ["Python", "FastAPI"],
                "workload": 20,
                "availability": "available",
                "performance_rating": 4.4,
            },
        ])

    def tearDown(self):
        self.tmp.cleanup()

    def test_workload_clamping_and_availability_flip(self):
        emp = self.service.adjust_workload("e2", 75)
        self.assertEqual(emp["workload"], 95)
        self.assertEqual(emp["availability"], "busy")

        emp_low = self.service.adjust_workload("e2", -200)
        self.assertEqual(emp_low["workload"], 0)
        self.assertEqual(emp_low["availability"], "available")

    def test_recommendation_penalizes_busy_high_workload(self):
        ranked = self.service.recommend_for_task("FastAPI backend", ["Python"])
        self.assertEqual(ranked[0]["id"], "e2")


if __name__ == "__main__":
    unittest.main()
