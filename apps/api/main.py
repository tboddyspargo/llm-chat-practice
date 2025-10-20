"""
FastAPI web application for the LLM chat service.
"""

import json
from contextlib import asynccontextmanager
import os
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from llm_chat_core import ChatAgent, create_llm_client, Conversation, Message, MessageRole

from api.connection_manager import ConnectionManager
from api.models import ChatRequest, ChatResponse, ConversationResponse

# Global state
conversations: Dict[str, Conversation] = {}
agent = ChatAgent(llm_client=create_llm_client("openai", api_key=os.getenv("OPENAI_API_KEY")))
manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    print("Starting LLM Chat API...")
    yield
    # Shutdown
    print("Shutting down LLM Chat API...")


app = FastAPI(
    title="LLM Chat API",
    description="API for LLM-based agentic chat application",
    version="0.1.0",
    lifespan=lifespan,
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
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {"message": "LLM Chat API", "version": "0.1.0"}


@app.get("/health")
async def health_check() -> Dict[str, str]:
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


@app.get("/conversations", response_model=List[ConversationResponse])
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
async def get_conversation(conversation_id: str) -> Dict[str, Any]:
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
async def send_message(conversation_id: str, request: ChatRequest):
    """Send a message to a conversation."""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conversation = conversations[conversation_id]

    try:
        # Process the message with the agent
        response = await agent.process_message(
            user_message=request.message,
            conversation_history=conversation.get_context(limit=20),  # Last 20 messages
        )

        # Add user message to conversation
        user_message = Message(role=MessageRole.USER, content=request.message)
        conversation.add_message(user_message)

        # Add agent response to conversation
        conversation.add_message(response.message)

        return ChatResponse(
            message=response.message.content,
            message_id=str(response.message.id),
            conversation_id=conversation_id,
            processing_time=response.processing_time,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str) -> None:
    """WebSocket endpoint for real-time chat."""
    await manager.connect(websocket, conversation_id)

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            if conversation_id not in conversations:
                await websocket.send_text(
                    json.dumps({"error": "Conversation not found"})
                )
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
            response_chunks: list[str] = []
            async for chunk in agent.stream_response(
                user_message=user_message,
                conversation_history=conversation.get_context(limit=20),
            ):
                response_chunks.append(chunk)
                await manager.send_message(
                    {"type": "assistant_chunk", "chunk": chunk}, conversation_id
                )

            # Create final response message
            full_response = "".join(response_chunks)
            assistant_msg = Message(
                role=MessageRole.ASSISTANT,
                content=full_response,
                metadata={"agent": agent.config.name},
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
        manager.disconnect(websocket, conversation_id)
    except Exception as e:
        await websocket.send_text(json.dumps({"error": str(e)}))
        manager.disconnect(websocket, conversation_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
