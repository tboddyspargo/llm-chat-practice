"""
LLM Chat Core - Core library for LLM-based agentic chat applications.
"""

__version__ = "0.1.0"

from .agents import ChatAgent, ToolUsingAgent
from .llm_client import LLMClient, create_llm_client
from .models import AgentConfig, AgentResponse, Conversation, Message, MessageRole

__all__ = [
    "AgentConfig",
    "AgentResponse",
    "ChatAgent",
    "Conversation",
    "LLMClient",
    "Message",
    "MessageRole",
    "ToolUsingAgent",
    "create_llm_client",
]
