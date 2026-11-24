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
