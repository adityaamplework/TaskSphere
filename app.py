"""
TaskSphere - Conversational Agent System (Async Version)

A context-aware, decision-making conversational agent using LangGraph,
LangChain, FastAPI, and OpenAI.

This is the main entry point for the FastAPI application.
All operations are fully async.
"""

import asyncio
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from src.core.exceptions import TaskSphereError
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.api.routes import chat_router as api_router, task_router, employee_router, stats_router
from src.configs.config import ALLOWED_ORIGINS
from src.configs.logging_config import configure_logging, get_logger
from src.main import chat

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup/shutdown events.
    """
    # Startup
    logger.info("TaskSphere Agent Starting...")
    print("🚀 TaskSphere Agent Starting...")
    print("=" * 50)
    print("Available endpoints:")
    print("  • POST /api/v1/chat - Send a message")
    print("  • GET  /api/v1/chat/{session_id}/history - Get history")
    print("  • DELETE /api/v1/chat/{session_id} - Clear session")
    print("  • GET  /api/v1/health - Health check")
    print("  • GET  /docs - Swagger UI")
    print("=" * 50)

    yield

    # Shutdown
    print("👋 TaskSphere Agent Shutting down...")


# Create FastAPI application
app = FastAPI(
    title="TaskSphere Agent API",
    description="""
    ## TaskSphere - Conversational Agent System
    
    A context-aware, decision-making conversational agent that:
    
    - **Understands** free-text human messages
    - **Remembers** context across conversations
    - **Reasons** about next steps
    - **Executes** tools when needed
    - **Responds** naturally
    
    ### Key Capabilities
    
    - Find the best employee for a task
    - Assign tasks to employees
    - Track and update task status
    - Answer questions about employees and tasks
    
    ### How It Works
    
    The agent uses a LangGraph workflow:
    
    1. **Understand** - Detect intent from message + context
    2. **Plan** - Decide what action to take
    3. **Execute** - Perform the action (tool call or chat)
    4. **Respond** - Generate natural language response
    
    The same session_id maintains conversation context across messages.
    """,
    version="1.2.0",
    lifespan=lifespan
)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Process-Time"] = f"{elapsed_ms:.2f}ms"
    return response


# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(TaskSphereError)
async def tasksphere_exception_handler(request: Request, exc: TaskSphereError):
    logger.warning("Domain error [%s] on %s: %s", exc.code, request.url.path, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "detail": exc.message},
    )


# Include API router
app.include_router(api_router)
app.include_router(task_router)
app.include_router(employee_router)
app.include_router(stats_router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "TaskSphere Agent API",
        "version": "1.2.0",
        "description": "Context-aware, decision-making conversational agent",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


# =============================================================================
# CLI CHAT INTERFACE (ASYNC)
# =============================================================================

async def run_cli_chat_async():
    """
    Run an interactive CLI chat session (async version).

    This is useful for testing the agent locally.
    """
    print("🤖 TaskSphere Agent Started!")
    print("=" * 50)
    print("I can help you with:")
    print("  • Finding the best employee for a task")
    print("  • Assigning tasks to employees")
    print("  • Tracking task status")
    print("  • Answering questions about your team")
    print("=" * 50)
    print("Type 'quit' to exit\n")

    session_id = "cli_session"

    while True:
        try:
            # Use asyncio-compatible input
            user_input = await asyncio.get_event_loop().run_in_executor(
                None, lambda: input("You: ").strip()
            )

            if not user_input:
                continue

            if user_input.lower() in ['quit', 'exit', 'bye']:
                print("👋 Goodbye!")
                break

            response = await chat(user_input, session_id)
            print(f"\n🤖 Assistant: {response}\n")

        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}\n")


def run_cli_chat():
    """Wrapper to run async CLI chat."""
    asyncio.run(run_cli_chat_async())


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        # Run CLI interface
        run_cli_chat()
    else:
        # Run FastAPI server
        uvicorn.run(
            "app:app", 
            host="0.0.0.0",
            port=8000,
            reload=True
        )
