import tempfile
import unittest
from unittest.mock import AsyncMock, patch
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


    async def test_task_crud_lifecycle(self):
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            create = await client.post(
                "/api/v1/tasks",
                json={"name": "Implement rate limiter", "assigned_to": "emp_001", "priority": "high"},
            )
            self.assertEqual(create.status_code, 201)
            task_id = create.json()["id"]
            self.assertEqual(create.json()["assigned_to_name"], "Priya Patel")

            listed = await client.get("/api/v1/tasks?priority=high")
            self.assertEqual(listed.status_code, 200)
            self.assertEqual(listed.json()["total"], 1)

            patched = await client.patch(f"/api/v1/tasks/{task_id}", json={"status": "in_progress"})
            self.assertEqual(patched.status_code, 200)
            self.assertEqual(patched.json()["status"], "in_progress")

            deleted = await client.delete(f"/api/v1/tasks/{task_id}")
            self.assertEqual(deleted.status_code, 200)

            missing = await client.get(f"/api/v1/tasks/{task_id}")
            self.assertEqual(missing.status_code, 404)


    async def test_employee_list_and_recommendation(self):
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            res = await client.get("/api/v1/employees?skill=FastAPI")
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["total"], 1)

            rec = await client.post(
                "/api/v1/employees/recommend",
                json={"task_name": "Build FastAPI service", "required_skills": ["Python"]},
            )
            self.assertEqual(rec.status_code, 200)
            self.assertEqual(rec.json()["recommended"]["id"], "emp_001")

            not_found = await client.get("/api/v1/employees/unknown_id")
            self.assertEqual(not_found.status_code, 404)


    async def test_chat_blank_message_rejected(self):
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            res = await client.post("/api/v1/chat", json={"message": "   ", "session_id": "s1"})
            self.assertEqual(res.status_code, 422)

    async def test_chat_mocked_response(self):
        with patch("src.api.routes.api_routes.chat", new=AsyncMock(return_value="Task assigned!")):
            async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
                res = await client.post("/api/v1/chat", json={"message": "Assign API task", "session_id": "s1"})
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.json()["response"], "Task assigned!")


    async def test_empty_patch_returns_400_and_long_filter_returns_422(self):
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            bad_patch = await client.patch("/api/v1/tasks/any_id", json={})
            self.assertEqual(bad_patch.status_code, 400)

            long_query = await client.get("/api/v1/tasks?priority=" + ("x" * 40))
            self.assertEqual(long_query.status_code, 422)


if __name__ == "__main__":
    unittest.main()
