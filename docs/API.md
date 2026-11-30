# TaskSphere REST API Reference

Base URL: `http://localhost:8000/api/v1`

## Chat Endpoints

### `POST /chat`
Send a message to the LangGraph agent.
```json
{
  "message": "Recommend someone for a FastAPI backend optimization task",
  "session_id": "user_123"
}
```

### `POST /chat/stream`
Streams agent tokens using `text/event-stream`.

### `GET /chat/{session_id}/history`
Returns messages, `current_task`, `current_employee`, and `pending_action`.

### `DELETE /chat/{session_id}`
Clears the session state from memory.

## Task & Employee Endpoints

- `GET /tasks?status=&priority=&assigned_to=` (case-insensitive filters; `assigned_to` matches ID or partial employee name)
- `POST /tasks`
- `PATCH /tasks/{task_id}`
- `DELETE /tasks/{task_id}`
- `GET /employees?department=&availability=&skill=`
- `POST /employees/recommend`
- `GET /stats`
- `GET /health`
