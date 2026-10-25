"""
FastAPI Routes for TaskSphere Agent (Async Version)

This module defines the REST API endpoints for the chat interface.
All endpoints are fully async.
"""

from typing import Optional, List
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.main import chat, stream_chat, get_conversation_state, clear_conversation


router = APIRouter(prefix="/api/v1", tags=["chat"])


# =============================================================================
# REQUEST/RESPONSE MODELS
# =============================================================================

from pydantic import field_validator


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., min_length=1, max_length=4000, description="The user's message")
    session_id: Optional[str] = Field(
        default="default",
        min_length=1,
        max_length=128,
        description="Session ID for conversation continuity"
    )

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message cannot be empty or whitespace")
        return v.strip()


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str = Field(..., description="The agent's response")
    session_id: str = Field(..., description="Session ID used")


class MessageItem(BaseModel):
    """A single message in conversation history."""
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")


class ConversationHistoryResponse(BaseModel):
    """Response model for conversation history."""
    session_id: str
    messages: List[MessageItem]
    current_task: Optional[dict] = None
    current_employee: Optional[dict] = None
    pending_action: Optional[dict] = None


class StatusResponse(BaseModel):
    """Generic status response."""
    success: bool
    message: str


# =============================================================================
# API ENDPOINTS (ALL ASYNC)
# =============================================================================

@router.post("/chat", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest):
    """
    Send a message to the TaskSphere agent.

    The agent maintains conversation context using the session_id.
    Use the same session_id for multi-turn conversations.

    **Example:**
    ```json
    {
        "message": "I have a new task: Payment API Optimization",
        "session_id": "user_123"
    }
    ```
    """
    try:
        response = await chat(
            user_input=request.message,
            thread_id=request.session_id
        )

        return ChatResponse(
            response=response,
            session_id=request.session_id
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing message: {str(e)}"
        )


@router.post("/chat/stream")
async def stream_chat_message(request: ChatRequest):
    """Stream agent response chunks as Server-Sent Events."""
    async def event_generator():
        try:
            async for chunk in stream_chat(
                user_input=request.message,
                thread_id=request.session_id or "default",
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as exc:
            yield f"data: [ERROR] {str(exc)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/chat/{session_id}/history", response_model=ConversationHistoryResponse)
async def get_conversation_history(session_id: str):
    """
    Get the conversation history and current state for a session.

    This includes:
    - All messages in the conversation
    - Current task being discussed
    - Recommended/discussed employee
    - Any pending actions
    """
    try:
        state = await get_conversation_state(session_id)

        if not state:
            return ConversationHistoryResponse(
                session_id=session_id,
                messages=[],
                current_task=None,
                current_employee=None,
                pending_action=None
            )

        # Convert messages to response format
        messages = []
        for msg in state.get("messages", []):
            if hasattr(msg, "content"):
                role = "user" if msg.__class__.__name__ == "HumanMessage" else "assistant"
                messages.append(MessageItem(role=role, content=msg.content))

        return ConversationHistoryResponse(
            session_id=session_id,
            messages=messages,
            current_task=state.get("current_task"),
            current_employee=state.get("current_employee"),
            pending_action=state.get("pending_action")
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving conversation: {str(e)}"
        )


@router.delete("/chat/{session_id}", response_model=StatusResponse)
async def clear_session(session_id: str):
    """
    Clear the conversation history for a session.

    This resets the conversation state, including:
    - Message history
    - Current task context
    - Pending actions
    """
    try:
        success = await clear_conversation(session_id)

        return StatusResponse(
            success=success,
            message=f"Session '{session_id}' cleared successfully" if success
            else f"Could not clear session '{session_id}'"
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error clearing session: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """
    Health check endpoint with live dataset diagnostics.
    """
    from datetime import datetime, timezone
    from src.services.employee_service import EmployeeService
    from src.services.task_service import TaskService

    return {
        "status": "healthy",
        "service": "TaskSphere Agent API",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "employees_loaded": len(EmployeeService().load_employees()),
        "tasks_loaded": len(TaskService().load_tasks()),
    }
