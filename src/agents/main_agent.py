"""
Main Agent Configuration for TaskSphere

This module configures the LLM and provides access to the compiled agent.
"""

from langchain_openai import ChatOpenAI
from src.configs.config import OPENAI_API_KEY, MODEL_NAME, MODEL_TEMPERATURE
from src.utils.tools.tools import ALL_TOOLS


# Initialize the language model
llm = ChatOpenAI(
    model=MODEL_NAME,
    temperature=MODEL_TEMPERATURE,
    api_key=OPENAI_API_KEY,
)

# Bind tools to the LLM for tool-calling capability
llm_with_tools = llm.bind_tools(ALL_TOOLS)


def get_llm():
    """Get the configured LLM instance."""
    return llm


def get_llm_with_tools():
    """Get the LLM with tools bound."""
    return llm_with_tools
