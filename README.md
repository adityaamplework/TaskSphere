# TaskSphere Backend

A context-aware, conversational AI task management and employee workload allocation backend built with **FastAPI**, **LangGraph**, **LangChain**, and **Pydantic**.

## Features

- **Conversational LangGraph Agent**: Multi-turn state machine (`understand -> plan -> action -> respond`) with session memory.
- **Intelligent Employee Matching**: Scores candidates by skill alignment, current workload, availability, and performance rating.
- **Async REST & Streaming API**: Full async FastAPI endpoints for chat, SSE streaming, tasks CRUD, employee directory, and dashboard metrics.
- **Atomic JSON Persistence**: Safe atomic file storage for tasks and employee records.

## Setup

1. Copy `.env.example` to `.env` and set your `OPENAI_API_KEY`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the API server:
   ```bash
   python app.py
   ```

## Key API Endpoints

- `POST /api/v1/chat` — Send a conversational message to the TaskSphere agent
- `POST /api/v1/chat/stream` — Stream agent responses via SSE
- `GET /api/v1/tasks` / `POST /api/v1/tasks` / `PATCH /api/v1/tasks/{task_id}` / `DELETE /api/v1/tasks/{task_id}`
- `GET /api/v1/employees` / `POST /api/v1/employees/recommend`
- `GET /api/v1/stats` & `GET /api/v1/health`

## Running Tests

```bash
python -m unittest discover -s tests -v
```
