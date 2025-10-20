"""
Pydantic models for the FastAPI application.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """Request model for chat messages."""

    message: str
    stream: bool = False


class ChatResponse(BaseModel):
    """Response model for chat messages."""

    message: str
    message_id: str
    conversation_id: str
    processing_time: Optional[float] = None


class ConversationResponse(BaseModel):
    """Response model for conversation metadata."""

    id: str
    title: str
    created_at: datetime
    message_count: int


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str
    detail: Optional[str] = None
