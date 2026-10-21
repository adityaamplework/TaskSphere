"""API router exports."""

from src.api.routes.api_routes import router as chat_router
from src.api.routes.task_routes import router as task_router
from src.api.routes.employee_routes import router as employee_router
from src.api.routes.stats_routes import router as stats_router

__all__ = ["chat_router", "task_router", "employee_router", "stats_router"]
