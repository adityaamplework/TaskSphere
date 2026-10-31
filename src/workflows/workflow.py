"""
LangGraph Workflow for TaskSphere Conversational Agent

This workflow orchestrates the conversation flow:
understand → plan → [action] → respond

The graph handles multi-turn conversations with state persistence.
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.api.schemas.states import ConversationState
from src.utils.nodes.nodes import (
    understand_user,
    planner,
    recommend_employee,
    compare_employees,
    handle_confirmation,
    cancel_action,
    get_employee_info,
    update_status_node,
    get_task_info,
    chat_node,
    clarify_node,
    response_generator,
    assign_node
)


def route_after_planner(state: ConversationState) -> str:
    """
    Route to the appropriate node based on planner decision.
    """
    next_node = state.get("next_node", "chat")

    # Map next_node to actual node names
    valid_nodes = {
        "recommend": "recommend",
        "compare": "compare",
        "assign": "assign",
        "confirm": "confirm",
        "cancel": "cancel",
        "employee_info": "employee_info",
        "update_status": "update_status",
        "task_info": "task_info",
        "chat": "chat",
        "clarify": "clarify",
        "respond": "respond"
    }

    return valid_nodes.get(next_node, "chat")


def route_after_action(state: ConversationState) -> str:
    """
    Route after an action node - usually to response generator.
    """
    if state.get("error"):
        return "respond"

    next_node = state.get("next_node")
    if next_node == "respond":
        return "respond"
    elif next_node:
        return next_node

    return END


def build_workflow() -> StateGraph:
    """
    Build the complete LangGraph workflow.

    Flow:
    ┌──────────────┐
    │  understand  │
    └──────┬───────┘
           │
    ┌──────▼───────┐
    │   planner    │
    └──────┬───────┘
           │
      ┌────┴────┬────────┬─────────┬────────┬──────────┐
      │         │        │         │        │          │
    ┌─▼──┐  ┌───▼──┐  ┌──▼───┐  ┌──▼───┐  ┌─▼────┐  ┌──▼────┐
    │rec.│  │comp. │  │assign│  │conf. │  │chat  │  │clarify│
    └─┬──┘  └───┬──┘  └──┬───┘  └──┬───┘  └─┬────┘  └──┬────┘
      │         │        │         │        │          │
      └─────────┴────────┴────┬────┴────────┴──────────┘
                              │
                       ┌──────▼───────┐
                       │   respond    │
                       └──────┬───────┘
                              │
                             END
    """

    # Create the graph with ConversationState
    graph = StateGraph(ConversationState)

    # Add all nodes
    graph.add_node("understand", understand_user)
    graph.add_node("plan", planner)
    graph.add_node("recommend", recommend_employee)
    graph.add_node("compare", compare_employees)
    graph.add_node("assign", assign_node)
    graph.add_node("confirm", handle_confirmation)
    graph.add_node("cancel", cancel_action)
    graph.add_node("employee_info", get_employee_info)
    graph.add_node("update_status", update_status_node)
    graph.add_node("task_info", get_task_info)
    graph.add_node("chat", chat_node)
    graph.add_node("clarify", clarify_node)
    graph.add_node("respond", response_generator)

    # Set entry point
    graph.set_entry_point("understand")

    # understand → plan
    graph.add_edge("understand", "plan")

    # plan → conditional routing
    graph.add_conditional_edges(
        "plan",
        route_after_planner,
        {
            "recommend": "recommend",
            "compare": "compare",
            "assign": "assign",
            "confirm": "confirm",
            "cancel": "cancel",
            "employee_info": "employee_info",
            "update_status": "update_status",
            "task_info": "task_info",
            "chat": "chat",
            "clarify": "clarify",
            "respond": "respond"
        }
    )

    # Action nodes → respond or END
    for node in ["recommend", "compare", "assign", "confirm", "cancel",
                 "employee_info", "update_status", "task_info", "clarify"]:
        graph.add_conditional_edges(
            node,
            route_after_action,
            {
                "respond": "respond",
                END: END    
            }
        )

    # chat → END (chat generates its own response)
    graph.add_edge("chat", END)

    # respond → END
    graph.add_edge("respond", END)

    return graph


def create_agent():
    """
    Create the compiled agent with memory checkpointing.
    """
    graph = build_workflow()

    # Add memory saver for multi-turn conversations
    memory = MemorySaver()

    # Compile the graph
    agent = graph.compile(checkpointer=memory)

    return agent


# Create the main agent instance
chatbot = create_agent()
