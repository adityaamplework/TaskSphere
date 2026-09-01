"""
Conversation State Schema for TaskSphere Agent

This module defines the comprehensive state structure that enables
the agent to maintain context across multi-turn conversations.
"""

from typing import TypedDict, Optional, List, Any, Literal
from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


class PendingAction(BaseModel):
    """Represents an action waiting for user confirmation."""
    action_type: Literal["assign", "update_status", "cancel", "compare"] = Field(
        description="Type of action pending"
    )
    task_name: Optional[str] = Field(
        default=None, description="Task being acted upon")
    employee_id: Optional[str] = Field(
        default=None, description="Target employee ID")
    employee_name: Optional[str] = Field(
        default=None, description="Target employee name")
    additional_data: Optional[dict] = Field(
        default=None, description="Any extra data needed")


class TaskContext(BaseModel):
    """Current task being discussed in the conversation."""
    task_id: Optional[str] = Field(
        default=None, description="Unique task identifier")
    task_name: Optional[str] = Field(
        default=None, description="Task name/title")
    task_description: Optional[str] = Field(
        default=None, description="Task description")
    priority: Optional[str] = Field(
        default=None, description="Task priority level")
    status: Optional[str] = Field(
        default=None, description="Current task status")


class EmployeeContext(BaseModel):
    """Employee currently being discussed or recommended."""
    employee_id: Optional[str] = Field(default=None, description="Employee ID")
    employee_name: Optional[str] = Field(
        default=None, description="Employee name")
    skills: Optional[List[str]] = Field(
        default=None, description="Employee skills")
    workload: Optional[int] = Field(
        default=None, description="Current workload percentage")
    recommendation_reason: Optional[str] = Field(
        default=None, description="Why this employee was recommended")


class ConversationState(MessagesState):
    """
    Complete conversation state for the TaskSphere agent.

    This state maintains:
    - Full message history (via MessagesState)
    - Current task context
    - Recommended/discussed employee
    - Pending actions awaiting confirmation
    - Detected intent from last message
    - Routing decisions
    """

    # Current task being discussed
    current_task: Optional[dict] = None

    # Employee context (recommended or discussed)
    current_employee: Optional[dict] = None

    # Pending action waiting for confirmation
    pending_action: Optional[dict] = None

    # Last detected intent
    intent: Optional[str] = None

    # Intent confidence score
    intent_confidence: Optional[float] = None

    # Additional context extracted from conversation
    context: Optional[dict] = None

    # Flag indicating if we're waiting for confirmation
    awaiting_confirmation: bool = False

    # Next node to route to (set by planner)
    next_node: Optional[str] = None

    # Last tool result (for response generation)
    last_tool_result: Optional[dict] = None

    # Error state
    error: Optional[str] = None


# Type alias for cleaner imports
AgentState = ConversationState
