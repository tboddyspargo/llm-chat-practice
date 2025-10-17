# LLM Chat Monorepo

A monorepo containing a custom LLM-based agentic chat application built with Python, FastAPI, and Streamlit.

## 🏗️ Architecture

```
llm-chat-practice/
├── packages/
│   └── llm-chat-core/          # Core Python library package
│       ├── src/llm_chat_core/  # Source code
│       │   ├── models.py       # Data models (Message, Conversation, etc.)
│       │   ├── agents.py       # AI agent implementations
│       │   ├── llm_client.py   # LLM client abstractions
│       │   └── __init__.py
│       ├── tests/              # Unit tests
│       └── pyproject.toml      # Package configuration
├── apps/
│   ├── api/                    # FastAPI web application
│   │   ├── main.py            # FastAPI app with REST endpoints
│   │   ├── models.py          # API request/response models
│   │   ├── connection_manager.py # WebSocket manager
│   │   ├── Dockerfile         # API container
│   │   └── requirements.txt
│   └── ui/                     # Streamlit UI application
│       ├── main.py            # Streamlit chat interface
│       ├── Dockerfile         # UI container
│       └── requirements.txt
├── docker-compose.yml          # Multi-service orchestration
├── Makefile                    # Development commands
├── .env.example                # Environment variables template
└── README.md                   # This file
```

## 🚀 Quick Start

### Option 1: Using Make (Recommended)

```bash
# Complete development setup
make dev-setup

# Edit .env with your OpenAI API key
cp .env.example .env
# Edit .env file

# Run services (in separate terminals)
make run-api    # Terminal 1: API at http://localhost:8000
make run-ui     # Terminal 2: UI at http://localhost:8501
```

### Option 2: Using Docker Compose

```bash
# Set up environment
cp .env.example .env
# Edit .env with your OpenAI API key

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### Option 3: Manual Setup

```bash
# 1. Install core library
pip install -e packages/llm-chat-core

# 2. Install API dependencies
pip install -r apps/api/requirements.txt

# 3. Install UI dependencies  
pip install -r apps/ui/requirements.txt

# 4. Set up environment
cp .env.example .env
# Edit .env file

# 5. Run API (Terminal 1)
cd apps/api
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 6. Run UI (Terminal 2)
cd apps/ui
streamlit run main.py
```

## 🎯 Components

### Core Library (`packages/llm-chat-core`)

- **Models**: Pydantic models for messages, conversations, and agent responses
- **Agents**: Configurable AI agents with LLM integration
- **LLM Client**: Abstract interface supporting OpenAI and other providers
- **Utilities**: Shared functionality across applications

### API Service (`apps/api`)

- **REST API**: CRUD operations for conversations and messages
- **WebSocket**: Real-time chat with streaming responses
- **FastAPI**: Modern async web framework with automatic docs
- **Health Checks**: Monitoring and status endpoints

### UI Application (`apps/ui`)

- **Streamlit Interface**: Modern web-based chat UI
- **Real-time Chat**: Message streaming and conversation management
- **Responsive Design**: Works on desktop and mobile
- **API Integration**: Direct connection to FastAPI backend

## 🔧 Development

### Available Commands

```bash
make help           # Show all available commands
make install        # Install all dependencies
make install-dev    # Install with development dependencies
make test           # Run tests
make lint           # Run code linting
make format         # Format code with black/isort
make clean          # Clean build artifacts
```

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
OPENAI_API_KEY=your_openai_api_key_here
API_HOST=0.0.0.0
API_PORT=8000
UI_PORT=8501
DEBUG=true
```

### Adding New Features

1. **Core Logic**: Add to `packages/llm-chat-core/src/llm_chat_core/`
2. **API Endpoints**: Add to `apps/api/main.py`
3. **UI Components**: Add to `apps/ui/main.py`
4. **Tests**: Add to respective `tests/` directories

## 📚 API Documentation

When the API is running, visit:

- Interactive docs: <http://localhost:8000/docs>
- ReDoc format: <http://localhost:8000/redoc>
- Health check: <http://localhost:8000/health>

## 🐳 Docker

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f api ui
```

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test file
cd packages/llm-chat-core
python -m pytest tests/test_models.py -v
```

## 📝 License

MIT License - see individual package files for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Run `make format` and `make lint`
5. Submit a pull request

## 🎯 Roadmap

- [ ] Authentication and user management
- [ ] Conversation persistence (database)
- [ ] Multiple LLM provider support
- [ ] Function calling / tool usage
- [ ] RAG (Retrieval Augmented Generation)
- [ ] Chat history export/import
- [ ] Advanced agent configurations
- [ ] Performance monitoring
