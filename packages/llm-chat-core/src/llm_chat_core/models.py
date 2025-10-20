"""
Data models for the LLM chat application.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, ConfigDict


def _utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


class MessageRole(str, Enum):
    """Message role enumeration."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(BaseModel):
    """A chat message."""

    id: UUID = Field(default_factory=uuid4)
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=_utc_now)
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
        }
    )


class Conversation(BaseModel):
    """A conversation containing multiple messages."""

    id: UUID = Field(default_factory=uuid4)
    title: str = "New Conversation"
    messages: list[Message] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def add_message(self, message: Message) -> None:
        """Add a message to the conversation."""
        self.messages.append(message)
        self.updated_at = _utc_now()

    def get_context(self, limit: Optional[int] = None) -> list[Message]:
        """Get conversation context, optionally limited to recent messages."""
        if limit is None:
            return self.messages
        return self.messages[-limit:]

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
        }
    )


class AgentResponse(BaseModel):
    """Response from an AI agent."""

    message: Message
    thinking: Optional[str] = None
    actions_taken: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    processing_time: Optional[float] = None


class AgentConfig(BaseModel):
    """Configuration for an AI agent."""

    name: str
    description: str
    system_prompt: str
    model_name: str = "gpt-4"
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    tools: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
