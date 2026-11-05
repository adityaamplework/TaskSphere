"""
Main Entry Point for TaskSphere Agent (Async Version)

This module provides the async chat functions that interface with the LangGraph workflow.
"""

from typing import Optional, Dict, Any, AsyncGenerator
from langchain_core.messages import HumanMessage, AIMessage

from src.workflows.workflow import chatbot
from src.api.schemas.states import ConversationState


async def chat(
    user_input: str,
    thread_id: str = "default",
    initial_state: Optional[Dict[str, Any]] = None
) -> str:
    """
    Send a message to the chatbot and get a response (async).

    This function maintains conversation state across multiple calls
    with the same thread_id.

    Args:
        user_input: The user's message
        thread_id: Conversation thread ID for maintaining context
        initial_state: Optional initial state to merge with input

    Returns:
        The chatbot's response as a string
    """
    config = {"configurable": {"thread_id": thread_id}}

    # Create the input state
    input_state = {
        "messages": [HumanMessage(content=user_input)]
    }

    # Merge with any initial state provided
    if initial_state:
        for key, value in initial_state.items():
            if key != "messages":
                input_state[key] = value

    # Stream the response asynchronously
    response = None
    async for event in chatbot.astream(input_state, config, stream_mode="values"):
        if event.get("messages"):
            last_message = event["messages"][-1]
            if isinstance(last_message, AIMessage):
                response = last_message

    return response.content if response else "I couldn't process your request. Please try again."


async def get_conversation_state(thread_id: str) -> Optional[ConversationState]:
    """
    Get the current state of a conversation (async).

    Args:
        thread_id: The conversation thread ID

    Returns:
        The current conversation state or None
    """
    config = {"configurable": {"thread_id": thread_id}}

    try:
        state = await chatbot.aget_state(config)
        return state.values if state else None
    except Exception:
        return None


async def clear_conversation(thread_id: str) -> bool:
    """
    Clear the conversation history for a thread (async).

    Args:
        thread_id: The conversation thread ID to clear

    Returns:
        True if cleared or not present, False on error
    """
    try:
        checkpointer = getattr(chatbot, "checkpointer", None)
        storage = getattr(checkpointer, "storage", None)
        if isinstance(storage, dict) and thread_id in storage:
            del storage[thread_id]
        return True
    except Exception:
        return False


async def stream_chat(
    user_input: str,
    thread_id: str = "default"
) -> AsyncGenerator[str, None]:
    """
    Stream the chat response for real-time output (async generator).

    Args:
        user_input: The user's message
        thread_id: Conversation thread ID

    Yields:
        Chunks of the response as they're generated
    """
    config = {"configurable": {"thread_id": thread_id}}

    input_state = {
        "messages": [HumanMessage(content=user_input)]
    }

    async for event in chatbot.astream(input_state, config, stream_mode="values"):
        if event.get("messages"):
            last_message = event["messages"][-1]
            if isinstance(last_message, AIMessage):
                yield last_message.content


async def stream_chat_events(
    user_input: str,
    thread_id: str = "default"
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Stream all events from the chat for debugging/monitoring (async generator).

    Args:
        user_input: The user's message
        thread_id: Conversation thread ID

    Yields:
        Event dictionaries with node information and state updates
    """
    config = {"configurable": {"thread_id": thread_id}}

    input_state = {
        "messages": [HumanMessage(content=user_input)]
    }

    async for event in chatbot.astream(input_state, config, stream_mode="updates"):
        yield event
