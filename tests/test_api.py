import tempfile
import unittest
import httpx

from app import app
from src.services.task_service import TaskService
from src.services.employee_service import EmployeeService
from src.api.routes import task_routes, employee_routes, stats_routes


class TestTaskSphereAPI(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.task_svc = TaskService(self.tmp.name)
        self.emp_svc = EmployeeService(self.tmp.name)
        self.emp_svc.save_employees([
            {
                "id": "emp_001",
                "name": "Priya Patel",
                "role": "ML Engineer",
                "department": "AI",
                "skills": ["Python", "LangChain", "FastAPI"],
                "workload": 35,
                "performance_rating": 4.7,
                "availability": "available",
            }
        ])
        self.task_svc.save_tasks([])
        task_routes._task_service = self.task_svc
        task_routes._employee_service = self.emp_svc
        employee_routes._employee_service = self.emp_svc
        stats_routes._task_service = self.task_svc
        stats_routes._employee_service = self.emp_svc
        self.transport = httpx.ASGITransport(app=app)

    def tearDown(self):
        self.tmp.cleanup()

    async def test_root_and_health(self):
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            r = await client.get("/")
            self.assertEqual(r.status_code, 200)
            self.assertIn("X-Process-Time", r.headers)

            h = await client.get("/api/v1/health")
            self.assertEqual(h.status_code, 200)
            self.assertEqual(h.json()["status"], "healthy")

    async def test_stats_endpoint(self):
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            s = await client.get("/api/v1/stats")
            self.assertEqual(s.status_code, 200)
            body = s.json()
            self.assertEqual(body["total_employees"], 1)
            self.assertEqual(body["average_workload"], 35.0)


if __name__ == "__main__":
    unittest.main()
