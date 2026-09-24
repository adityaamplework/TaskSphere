"""Domain exception hierarchy for TaskSphere backend."""


class TaskSphereError(Exception):
    """Base domain exception for TaskSphere."""

    def __init__(self, message: str, status_code: int = 400, code: str = "tasksphere_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class TaskNotFoundError(TaskSphereError):
    """Raised when a requested task does not exist."""

    def __init__(self, identifier: str):
        super().__init__(
            message=f"Task '{identifier}' not found",
            status_code=404,
            code="task_not_found",
        )


class EmployeeNotFoundError(TaskSphereError):
    """Raised when a requested employee does not exist."""

    def __init__(self, identifier: str):
        super().__init__(
            message=f"Employee '{identifier}' not found",
            status_code=404,
            code="employee_not_found",
        )


class ValidationError(TaskSphereError):
    """Raised when domain validation fails."""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            status_code=422,
            code="validation_error",
        )
