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


if __name__ == "__main__":
    unittest.main()
