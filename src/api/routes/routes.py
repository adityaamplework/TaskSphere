from src.api.schemas.states import AgentState
from typing import Annotated, TypedDict, Literal

# Define the routing function
def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """Determine whether to continue with tools or end the conversation."""
    messages = state["messages"]
    last_message = messages[-1]
    
    # If the last message has tool calls, route to tools
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    # Otherwise, end the conversation
    return "end"