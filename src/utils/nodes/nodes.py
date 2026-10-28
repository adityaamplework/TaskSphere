"""
Graph Nodes for TaskSphere Conversational Agent (Async Version)

These nodes form the processing pipeline:
understand_user → planner → [action node] → response_generator

All nodes are async for better performance and scalability.
"""

import json
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from src.api.schemas.states import ConversationState
from src.core.prompts.prompts import (
    INTENT_UNDERSTANDING_PROMPT,
    PLANNER_PROMPT,
    RESPONSE_GENERATOR_PROMPT,
    CONFIRMATION_PROMPT,
    EMPLOYEE_RECOMMENDATION_PROMPT,
    EMPLOYEE_COMPARISON_PROMPT,
    SYSTEM_PROMPT
)
from src.utils.tools.tools import (
    get_all_employees,
    get_employee_by_name,
    find_best_employee_for_task,
    assign_task_to_employee,
    get_task_status,
    update_task_status,
    TOOLS_BY_NAME
)
from src.configs.config import OPENAI_API_KEY, MODEL_NAME, MODEL_TEMPERATURE


_llm_instance: Optional[ChatOpenAI] = None


def get_llm() -> ChatOpenAI:
    """Lazily construct the ChatOpenAI client so helpers can be tested without an API key."""
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = ChatOpenAI(
            model=MODEL_NAME,
            temperature=MODEL_TEMPERATURE,
            api_key=OPENAI_API_KEY,
        )
    return _llm_instance


class _LazyLLMProxy:
    def __getattr__(self, item):
        return getattr(get_llm(), item)


llm = _LazyLLMProxy()


def _get_conversation_context(state: ConversationState) -> str:
    """Extract conversation context from message history."""
    messages = state.get("messages", [])
    if not messages:
        return "No previous conversation."

    context_parts = []
    # Get last 10 messages for context
    for msg in messages[-10:]:
        if isinstance(msg, HumanMessage):
            context_parts.append(f"User: {msg.content}")
        elif isinstance(msg, AIMessage):
            context_parts.append(f"Assistant: {msg.content}")

    return "\n".join(context_parts) if context_parts else "No previous conversation."


def _parse_json_response(response: str) -> Dict[str, Any]:
    """Parse JSON from LLM response, handling markdown code blocks and extra prose."""
    clean = (response or "").strip()
    if "```json" in clean:
        clean = clean.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in clean:
        clean = clean.split("```", 1)[1].split("```", 1)[0].strip()

    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        start = clean.find("{")
        end = clean.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(clean[start : end + 1])
            except json.JSONDecodeError:
                pass
        return {"error": "Failed to parse response", "raw": response}


# =============================================================================
# NODE: UNDERSTAND USER (ASYNC)
# =============================================================================

async def understand_user(state: ConversationState) -> Dict[str, Any]:
    """
    Understand the user's intent from their message and conversation context.
    This is the first node in the pipeline.
    """
    messages = state.get("messages", [])
    if not messages:
        return {"intent": "unclear", "intent_confidence": 0.0}

    last_message = messages[-1]
    if not isinstance(last_message, HumanMessage):
        return {"intent": "unclear", "intent_confidence": 0.0}

    user_message = last_message.content

    # Build the prompt with context
    prompt = INTENT_UNDERSTANDING_PROMPT.format(
        conversation_context=_get_conversation_context(state),
        current_task=json.dumps(state.get("current_task")) if state.get(
            "current_task") else "None",
        current_employee=json.dumps(state.get("current_employee")) if state.get(
            "current_employee") else "None",
        pending_action=json.dumps(state.get("pending_action")) if state.get(
            "pending_action") else "None",
        awaiting_confirmation=state.get("awaiting_confirmation", False),
        user_message=user_message
    )

    response = await llm.ainvoke([SystemMessage(content=prompt)])
    result = _parse_json_response(response.content)

    # Extract entities and update context
    extracted = result.get("extracted_entities", {})
    context = state.get("context", {}) or {}

    # Update task context if mentioned
    if extracted.get("task_name"):
        context["last_mentioned_task"] = extracted["task_name"]

    # Update employee context if mentioned
    if extracted.get("employee_name"):
        context["last_mentioned_employee"] = extracted["employee_name"]

    return {
        "intent": result.get("intent", "unclear"),
        "intent_confidence": result.get("confidence", 0.0),
        "context": context
    }


# =============================================================================
# NODE: PLANNER (ASYNC)
# =============================================================================

async def planner(state: ConversationState) -> Dict[str, Any]:
    """
    Decide what action to take based on the detected intent.
    Routes to the appropriate next node.
    """
    intent = state.get("intent", "unclear")
    confidence = state.get("intent_confidence", 0.0)

    # Build planner prompt
    prompt = PLANNER_PROMPT.format(
        intent=intent,
        confidence=confidence,
        current_task=json.dumps(state.get("current_task")) if state.get(
            "current_task") else "None",
        current_employee=json.dumps(state.get("current_employee")) if state.get(
            "current_employee") else "None",
        pending_action=json.dumps(state.get("pending_action")) if state.get(
            "pending_action") else "None",
        awaiting_confirmation=state.get("awaiting_confirmation", False),
        extracted_entities=json.dumps(state.get("context", {}))
    )

    response = await llm.ainvoke([SystemMessage(content=prompt)])
    result = _parse_json_response(response.content)

    next_node = result.get("next_node", "chat")

    # Map intents to nodes based on simple rules (faster than LLM for common cases)
    intent_to_node = {
        "confirm_action": "confirm",
        "cancel_action": "cancel",
        "recommend_employee": "recommend",
        "compare_employees": "compare",
        "assign_task": "assign",
        "ask_about_employee": "employee_info",
        "create_task": "chat",
        "update_task_status": "update_status",
        "get_task_info": "task_info",
        "general_chat": "chat",
        "unclear": "clarify"
    }

    # Use rule-based routing for high confidence, LLM for ambiguous cases
    if confidence > 0.8:
        next_node = intent_to_node.get(intent, "chat")

    return {
        "next_node": next_node,
        "context": {
            **(state.get("context", {}) or {}),
            "planner_reasoning": result.get("reasoning", "")
        }
    }


# =============================================================================
# NODE: RECOMMEND EMPLOYEE (ASYNC)
# =============================================================================

async def recommend_employee(state: ConversationState) -> Dict[str, Any]:
    """
    Find and recommend the best employee for a task.
    """
    context = state.get("context", {}) or {}
    task_name = context.get("last_mentioned_task") or (
        state.get("current_task", {}) or {}
    ).get("task_name", "the task")

    # Use the tool to find best employee (tools are sync, wrapped in async)
    result = await find_best_employee_for_task.ainvoke({"task_name": task_name})
    result_data = json.loads(result)

    if result_data.get("found") and result_data.get("recommended"):
        recommended = result_data["recommended"]
        return {
            "current_employee": {
                "employee_id": recommended.get("id"),
                "employee_name": recommended.get("name"),
                "skills": recommended.get("skills", []),
                "workload": recommended.get("workload", 0),
                "recommendation_reason": result_data.get("recommendation_reason", "")
            },
            "current_task": {
                "task_name": task_name,
                **(state.get("current_task", {}) or {})
            },
            "pending_action": {
                "action_type": "assign",
                "task_name": task_name,
                "employee_id": recommended.get("id"),
                "employee_name": recommended.get("name")
            },
            "awaiting_confirmation": True,
            "last_tool_result": result_data,
            "next_node": "respond"
        }

    return {
        "last_tool_result": result_data,
        "error": "Could not find suitable employee",
        "next_node": "respond"
    }


# =============================================================================
# NODE: COMPARE EMPLOYEES (ASYNC)
# =============================================================================

async def compare_employees(state: ConversationState) -> Dict[str, Any]:
    """
    Compare multiple employees for a task.
    """
    context = state.get("context", {}) or {}

    # Get all employees for comparison
    result = await get_all_employees.ainvoke({})
    result_data = json.loads(result)

    employees_to_compare = result_data.get("employees", [])
    task_name = context.get("last_mentioned_task", "the task")

    # Build comparison using LLM
    prompt = EMPLOYEE_COMPARISON_PROMPT.format(
        task_name=task_name,
        employees_to_compare=json.dumps(employees_to_compare, indent=2)
    )

    response = await llm.ainvoke([SystemMessage(content=prompt)])

    return {
        "last_tool_result": {
            "comparison": response.content,
            "employees": employees_to_compare
        },
        "next_node": "respond"
    }


# =============================================================================
# NODE: HANDLE CONFIRMATION (ASYNC)
# =============================================================================

async def handle_confirmation(state: ConversationState) -> Dict[str, Any]:
    """
    Handle user confirmation of a pending action.
    """
    pending = state.get("pending_action")
    if not pending:
        return {
            "last_tool_result": {"error": "No pending action to confirm"},
            "next_node": "respond"
        }

    # Check if user confirmed
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else ""

    prompt = CONFIRMATION_PROMPT.format(
        pending_action=json.dumps(pending),
        user_message=last_message
    )

    response = await llm.ainvoke([SystemMessage(content=prompt)])
    result = _parse_json_response(response.content)

    if result.get("is_confirmed", False):
        # Execute the pending action
        action_type = pending.get("action_type")

        if action_type == "assign":
            assign_result = await assign_task_to_employee.ainvoke({
                "task_name": pending.get("task_name", ""),
                "employee_id": pending.get("employee_id", ""),
                "employee_name": pending.get("employee_name", "")
            })
            return {
                "last_tool_result": json.loads(assign_result),
                "pending_action": None,
                "awaiting_confirmation": False,
                "next_node": "respond"
            }

    # User cancelled
    return {
        "last_tool_result": {"cancelled": True, "message": "Action cancelled"},
        "pending_action": None,
        "awaiting_confirmation": False,
        "next_node": "respond"
    }


# =============================================================================
# NODE: CANCEL ACTION (ASYNC)
# =============================================================================

async def cancel_action(state: ConversationState) -> Dict[str, Any]:
    """
    Cancel a pending action.
    """
    pending = state.get("pending_action")

    return {
        "last_tool_result": {
            "cancelled": True,
            "message": f"Cancelled: {pending.get('action_type', 'action')}" if pending else "Nothing to cancel"
        },
        "pending_action": None,
        "awaiting_confirmation": False,
        "next_node": "respond"
    }


# =============================================================================
# NODE: EMPLOYEE INFO (ASYNC)
# =============================================================================

async def get_employee_info(state: ConversationState) -> Dict[str, Any]:
    """
    Get information about a specific employee.
    """
    context = state.get("context", {}) or {}
    employee_name = context.get("last_mentioned_employee", "")

    if not employee_name:
        # Check current employee context
        current_emp = state.get("current_employee", {}) or {}
        employee_name = current_emp.get("employee_name", "")

    if employee_name:
        result = await get_employee_by_name.ainvoke({"employee_name": employee_name})
        result_data = json.loads(result)
    else:
        result_data = {"error": "No employee specified"}

    return {
        "last_tool_result": result_data,
        "next_node": "respond"
    }


# =============================================================================
# NODE: UPDATE TASK STATUS (ASYNC)
# =============================================================================

async def update_status_node(state: ConversationState) -> Dict[str, Any]:
    """
    Update the status of a task.
    """
    context = state.get("context", {}) or {}
    task_name = context.get("last_mentioned_task") or (
        state.get("current_task", {}) or {}
    ).get("task_name", "")

    # Extract status from context/message
    new_status = context.get("requested_status", "in_progress")

    if task_name:
        result = await update_task_status.ainvoke({
            "task_name": task_name,
            "new_status": new_status
        })
        result_data = json.loads(result)
    else:
        result_data = {"error": "No task specified"}

    return {
        "last_tool_result": result_data,
        "next_node": "respond"
    }


# =============================================================================
# NODE: TASK INFO (ASYNC)
# =============================================================================

async def get_task_info(state: ConversationState) -> Dict[str, Any]:
    """
    Get information about a task.
    """
    context = state.get("context", {}) or {}
    task_name = context.get("last_mentioned_task") or (
        state.get("current_task", {}) or {}
    ).get("task_name", "")

    if task_name:
        result = await get_task_status.ainvoke({"task_name": task_name})
        result_data = json.loads(result)
    else:
        result_data = {"error": "No task specified"}

    return {
        "last_tool_result": result_data,
        "next_node": "respond"
    }


# =============================================================================
# NODE: CHAT (GENERAL RESPONSE) (ASYNC)
# =============================================================================

async def chat_node(state: ConversationState) -> Dict[str, Any]:
    """
    Handle general chat and unclear intents.
    """
    messages = state.get("messages", [])

    # Build a response using the LLM
    system_msg = SystemMessage(content=SYSTEM_PROMPT)

    # Convert state messages to proper format
    formatted_messages = [system_msg]
    for msg in messages[-10:]:  # Last 10 messages for context
        if isinstance(msg, (HumanMessage, AIMessage)):
            formatted_messages.append(msg)

    response = await llm.ainvoke(formatted_messages)

    return {
        "messages": [response],
        "next_node": None  # End of this branch
    }


# =============================================================================
# NODE: CLARIFY (ASK FOR CLARIFICATION) (ASYNC)
# =============================================================================

async def clarify_node(state: ConversationState) -> Dict[str, Any]:
    """
    Ask for clarification when intent is unclear.
    """
    return {
        "last_tool_result": {
            "needs_clarification": True,
            "message": "I'm not quite sure what you'd like me to do. Could you please clarify?"
        },
        "next_node": "respond"
    }


# =============================================================================
# NODE: RESPONSE GENERATOR (ASYNC)
# =============================================================================

async def response_generator(state: ConversationState) -> Dict[str, Any]:
    """
    Generate a natural language response based on the action taken.
    """
    last_result = state.get("last_tool_result", {})
    current_task = state.get("current_task", {})
    current_employee = state.get("current_employee", {})
    pending_action = state.get("pending_action", {})
    awaiting_confirmation = state.get("awaiting_confirmation", False)

    prompt = RESPONSE_GENERATOR_PROMPT.format(
        conversation_history=_get_conversation_context(state),
        action_taken=state.get("intent", "general_chat"),
        result=json.dumps(
            last_result, indent=2) if last_result else "No specific result",
        current_task=json.dumps(current_task) if current_task else "None",
        current_employee=json.dumps(
            current_employee) if current_employee else "None",
        pending_action=json.dumps(pending_action) if pending_action else "None"
    )

    response = await llm.ainvoke([SystemMessage(content=prompt)])

    # If awaiting confirmation, add the confirmation prompt
    response_text = response.content
    if awaiting_confirmation and pending_action:
        emp_name = pending_action.get("employee_name", "them")
        task_name = pending_action.get("task_name", "the task")
        response_text += f"\n\nShould I assign '{task_name}' to {emp_name}?"

    return {
        "messages": [AIMessage(content=response_text)]
    }


# =============================================================================
# ASSIGN NODE (Sets up pending action) (ASYNC)
# =============================================================================

async def assign_node(state: ConversationState) -> Dict[str, Any]:
    """
    Set up task assignment as a pending action requiring confirmation.
    """
    context = state.get("context", {}) or {}
    current_employee = state.get("current_employee", {}) or {}
    current_task = state.get("current_task", {}) or {}

    # Get employee from context or current
    employee_name = context.get(
        "last_mentioned_employee") or current_employee.get("employee_name")
    employee_id = current_employee.get("employee_id")

    # If we don't have an employee, try to find one
    if employee_name and not employee_id:
        result = await get_employee_by_name.ainvoke({"employee_name": employee_name})
        result_data = json.loads(result)
        if result_data.get("found"):
            emp = result_data.get("employee", {})
            employee_id = emp.get("id")
            employee_name = emp.get("name")

    task_name = context.get("last_mentioned_task") or current_task.get(
        "task_name", "the task")

    return {
        "pending_action": {
            "action_type": "assign",
            "task_name": task_name,
            "employee_id": employee_id,
            "employee_name": employee_name
        },
        "awaiting_confirmation": True,
        "last_tool_result": {
            "action": "assign",
            "ready_to_assign": bool(employee_id and employee_name),
            "employee_name": employee_name,
            "task_name": task_name
        },
        "next_node": "respond"
    }
