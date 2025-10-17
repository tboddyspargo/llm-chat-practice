# FastAPI Chat API

RESTful API for the LLM-based chat application built with FastAPI.

## Features

- RESTful endpoints for chat operations
- WebSocket support for real-time messaging
- Conversation management
- Integration with llm-chat-core library

## Installation

```bash
pip install -r requirements.txt
```

## Running the API

```bash
# Development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production server
uvicorn main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check
- `POST /conversations` - Create new conversation
- `GET /conversations` - List conversations
- `GET /conversations/{id}` - Get conversation details
- `POST /conversations/{id}/messages` - Send message
- `WS /ws/{id}` - WebSocket for real-time chat

## Docker

```bash
docker build -t llm-chat-api .
docker run -p 8000:8000 llm-chat-api
```
