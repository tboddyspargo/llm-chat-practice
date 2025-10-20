"""
LLM Chat Core - Core library for LLM-based agentic chat applications.
"""

__version__ = "0.1.0"

from .agents import ChatAgent
from .llm_client import LLMClient, create_llm_client
from .models import AgentResponse, Conversation, Message, MessageRole, AgentConfig

__all__ = [
    "AgentConfig",
    "AgentResponse",
    "ChatAgent",
    "Conversation",
    "LLMClient",
    "Message",
    "MessageRole",
    "create_llm_client",
]
