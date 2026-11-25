# TaskSphere Backend Architecture

## LangGraph Workflow

The conversational agent orchestrates requests across four stages:

1. **Understand (`understand_user`)**: Classifies intent and extracts task/employee entities using conversation context.
2. **Plan (`planner`)**: Routes to the appropriate action node (`recommend`, `compare`, `assign`, `confirm`, `cancel`, `employee_info`, `task_info`, `update_status`, `clarify`, or `chat`).
3. **Execute (Action Nodes)**: Invokes domain tools backed by `TaskService` and `EmployeeService`.
4. **Respond (`response_generator`)**: Synthesizes a clear natural-language reply and prompts for confirmation on mutations.

## Layer Separation

- `src/api/routes/`: FastAPI routers and request/response validation
- `src/services/`: Business logic and atomic JSON persistence (`storage.py`)
- `src/utils/tools/`: LangChain `@tool` wrappers exposed to the agent
- `src/workflows/`: LangGraph `StateGraph` compilation and conditional routing
