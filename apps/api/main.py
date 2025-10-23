"""
FastAPI web application for the LLM chat service.
"""

import functools
import json
import logging
import os
import sys
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from llm_chat_core import ChatAgent, Conversation, Message, MessageRole, create_llm_client

from api.connection_manager import ConnectionManager
from api.models import ChatRequest, ChatResponse, ConversationResponse

logger = logging.getLogger(__name__)

# Global state
conversations: dict[str, Conversation] = {}
manager = ConnectionManager()


@dataclass
class ApiConfig:
    """Configuration for the API."""

    # LLM Provider Configuration
    llm_provider: str = field(default_factory=functools.partial(os.getenv, "LLM_PROVIDER", "openai"))

    # OpenAI-compatible LLM Configuration
    llm_base_url: str = field(default_factory=functools.partial(os.getenv, "LLM_BASE_URL", ""))
    llm_api_key: str = field(default_factory=functools.partial(os.getenv, "LLM_API_KEY", ""))

    # Model Configuration
    model_version: str = field(default_factory=functools.partial(os.getenv, "LLM_MODEL", ""))

    def get_llm_options(self) -> dict[str, Any]:
        """Get LLM options based on the provider."""
        options: dict[str, Any] = {}
        if self.llm_provider.lower() == "openai":
            if self.llm_base_url:
                options["base_url"] = self.llm_base_url
            options["api_key"] = self.llm_api_key
        return options


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("Starting LLM Chat API...")
    config = ApiConfig()

    # Create LLM client based on provider
    llm_client = create_llm_client(config.llm_provider.lower(), **config.get_llm_options())
    agent = ChatAgent(
        llm_client=llm_client,
        model_version=config.model_version,
        temperature=0.7,
    )

    logger.info(f"Using LLM provider: {config.llm_provider}")
    logger.info(f"Using model: {config.model_version}")

    yield {"agent": agent}
    # Shutdown
    logger.info("Shutting down LLM Chat API...")


app = FastAPI(
    title="LLM Chat API",
    description="API for LLM-based agentic chat application",
    version="0.1.0",
    lifespan=lifespan,
)


# Global exception handler for unhandled exceptions
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions globally."""
    status_code = getattr(exc, "status_code", 500)
    if not isinstance(status_code, int) or status_code >= 500:
        logger.exception(
            f"Unhandled exception in {request.method} {request.url}: {str(exc)}",
            exc_info=True,
            extra={
                "status_code": status_code,
                "method": request.method,
                "endpoint": request.url.path,
                "handler": endpoint.__name__ if (endpoint := request.scope.get("endpoint")) else "unknown",
                "url": str(request.url),
                "client_ip": request.client.host if request.client else "unknown",
                "user_agent": request.headers.get("user-agent", "unknown"),
            },
        )

    # Return a generic error response
    return JSONResponse(
        status_code=status_code,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "request_id": id(request),  # Simple request ID for tracking
        },
    )


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "LLM Chat API", "version": "0.1.0"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/conversations", response_model=ConversationResponse)
async def create_conversation(title: str = "New Conversation"):
    """Create a new conversation."""
    conversation = Conversation(title=title)
    conversations[str(conversation.id)] = conversation

    return ConversationResponse(
        id=str(conversation.id),
        title=conversation.title,
        created_at=conversation.created_at,
        message_count=len(conversation.messages),
    )


@app.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations():
    """List all conversations."""
    return [
        ConversationResponse(
            id=str(conv.id),
            title=conv.title,
            created_at=conv.created_at,
            message_count=len(conv.messages),
        )
        for conv in conversations.values()
    ]


@app.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str) -> dict[str, Any]:
    """Get a specific conversation."""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conversation = conversations[conversation_id]
    return {
        "id": str(conversation.id),
        "title": conversation.title,
        "messages": [
            {
                "id": str(msg.id),
                "role": msg.role.value,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": msg.metadata,
            }
            for msg in conversation.messages
        ],
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
    }


@app.post("/conversations/{conversation_id}/messages", response_model=ChatResponse)
async def send_message(conversation_id: str, chat_request: ChatRequest, request: Request):
    """Send a message to a conversation."""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conversation = conversations[conversation_id]
    agent: ChatAgent = request.state.agent

    # Process the message with the agent
    response = await agent.process_message(
        user_message=chat_request.message,
        conversation_history=conversation.get_context(limit=20),  # Last 20 messages
    )

    # Add user message to conversation
    user_message = Message(role=MessageRole.USER, content=chat_request.message)
    conversation.add_message(user_message)

    # Add agent response to conversation
    conversation.add_message(response.message)

    return ChatResponse(
        message=response.message.content,
        message_id=str(response.message.id),
        conversation_id=conversation_id,
        processing_time=response.processing_time,
    )


@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str, request: Request) -> None:
    """WebSocket endpoint for real-time chat."""
    await manager.connect(websocket, conversation_id)

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            if conversation_id not in conversations:
                await websocket.send_text(json.dumps({"error": "Conversation not found"}))
                continue

            conversation = conversations[conversation_id]
            user_message = message_data.get("message", "")

            if not user_message:
                continue

            # Add user message to conversation
            user_msg = Message(role=MessageRole.USER, content=user_message)
            conversation.add_message(user_msg)

            # Send user message to all clients
            await manager.send_message(
                {
                    "type": "user_message",
                    "message": user_message,
                    "message_id": str(user_msg.id),
                    "timestamp": user_msg.timestamp.isoformat(),
                },
                conversation_id,
            )

            # Generate streaming response
            agent: ChatAgent = request.state.agent
            response_chunks: list[str] = []
            async for chunk in agent.stream_response(
                user_message=user_message,
                conversation_history=conversation.get_context(limit=20),
            ):
                response_chunks.append(chunk)
                await manager.send_message({"type": "assistant_chunk", "chunk": chunk}, conversation_id)

            # Create final response message
            full_response = "".join(response_chunks)
            assistant_msg = Message(
                role=MessageRole.ASSISTANT,
                content=full_response,
                metadata={"agent": request.state.agent.config.name},
            )
            conversation.add_message(assistant_msg)

            # Send completion notification
            await manager.send_message(
                {
                    "type": "assistant_complete",
                    "message_id": str(assistant_msg.id),
                    "full_message": full_response,
                },
                conversation_id,
            )

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for conversation {conversation_id}")
        manager.disconnect(websocket, conversation_id)
    except Exception as e:
        logger.error(
            f"WebSocket error in conversation {conversation_id}: {str(e)}",
            exc_info=True,
            extra={
                "conversation_id": conversation_id,
                "websocket_client": str(websocket.client) if websocket.client else "unknown",
            },
        )
        try:
            await websocket.send_text(json.dumps({"error": "An unexpected error occurred"}))
        except Exception:
            # WebSocket might be closed, ignore send errors
            pass
        manager.disconnect(websocket, conversation_id)


LOGGING_FORMAT_STRING = "%(asctime)s%(msecs)d [%(levelname)s] %(name)s: %(message)s | %(extra)s"
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": True,
    "formatters": {
        "standard": {"format": LOGGING_FORMAT_STRING},
    },
    "handlers": {
        "default": {
            "formatter": "standard",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",  # Default is stderr
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.access": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.error": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.asgi": {"handlers": ["default"], "level": "WARNING", "propagate": False},
    },
}

if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(level=logging.INFO, format=LOGGING_FORMAT_STRING, handlers=[logging.StreamHandler(sys.stdout)])
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=LOGGING_CONFIG)
