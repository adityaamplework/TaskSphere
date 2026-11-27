import json
import os
import tempfile
import unittest
from unittest.mock import patch

from src.utils.tools import tools


SAMPLE_EMPLOYEES = [
    {
        "id": "emp_1",
        "name": "Aarav Sharma",
        "role": "Backend Engineer",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "workload": 30,
        "performance_rating": 4.8,
        "department": "Engineering",
        "availability": "available",
    },
    {
        "id": "emp_2",
        "name": "Meera Nair",
        "role": "Frontend Engineer",
        "skills": ["React", "TypeScript", "CSS"],
        "workload": 80,
        "performance_rating": 4.5,
        "department": "Engineering",
        "availability": "available",
    },
]


class TestToolsEmployeeLookup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "employees.json"), "w") as f:
            json.dump(SAMPLE_EMPLOYEES, f)
        with open(os.path.join(self.tmp.name, "tasks.json"), "w") as f:
            json.dump([], f)
        self.patcher = patch.object(tools, "DATA_DIR", self.tmp.name)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.tmp.cleanup()

    def test_get_all_employees(self):
        res = json.loads(tools.get_all_employees.invoke({}))
        self.assertEqual(res["count"], 2)

    def test_get_employee_by_name_partial(self):
        res = json.loads(tools.get_employee_by_name.invoke({"employee_name": "Aarav"}))
        self.assertTrue(res["found"])
        self.assertEqual(res["employee"]["id"], "emp_1")

    def test_find_best_employee_prefers_skill_and_low_workload(self):
        res = json.loads(
            tools.find_best_employee_for_task.invoke(
                {"task_name": "Build FastAPI endpoint", "required_skills": ["Python", "FastAPI"]}
            )
        )
        self.assertTrue(res["found"])
        self.assertEqual(res["recommended"]["id"], "emp_1")


    def test_assign_and_update_task_adjusts_workload(self):
        assign_res = json.loads(
            tools.assign_task_to_employee.invoke({
                "task_name": "Optimize DB query",
                "employee_id": "emp_1",
                "employee_name": "Aarav Sharma",
                "priority": "high",
            })
        )
        self.assertTrue(assign_res["success"])

        emp_res = json.loads(tools.get_employee_by_id.invoke({"employee_id": "emp_1"}))
        self.assertEqual(emp_res["employee"]["workload"], 45)

        update_res = json.loads(
            tools.update_task_status.invoke({
                "task_name": "Optimize DB query",
                "new_status": "completed",
            })
        )
        self.assertTrue(update_res["success"])
        emp_after = json.loads(tools.get_employee_by_id.invoke({"employee_id": "emp_1"}))
        self.assertEqual(emp_after["employee"]["workload"], 30)

    def test_unassign_task_resets_status_to_pending(self):
        tools.assign_task_to_employee.invoke({
            "task_name": "API Audit",
            "employee_id": "emp_1",
            "employee_name": "Aarav Sharma",
        })
        res = json.loads(tools.unassign_task.invoke({"task_name": "API Audit"}))
        self.assertTrue(res["success"])
        self.assertEqual(res["task"]["status"], "pending")
        self.assertIsNone(res["task"]["assigned_to"])


    def test_search_tasks_by_assignee(self):
        tools.assign_task_to_employee.invoke({
            "task_name": "Cache Layer",
            "employee_id": "emp_1",
            "employee_name": "Aarav Sharma",
        })
        res = json.loads(tools.search_tasks_by_assignee.invoke({"assignee": "Aarav"}))
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["tasks"][0]["name"], "Cache Layer")


if __name__ == "__main__":
    unittest.main()
