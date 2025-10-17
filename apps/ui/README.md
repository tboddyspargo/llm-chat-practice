# Streamlit Chat UI

A Streamlit-based user interface for the LLM chat application.

## Features

- Real-time chat interface
- Conversation management
- Message history
- Responsive design
- Integration with FastAPI backend

## Installation

```bash
pip install -r requirements.txt
```

## Running the UI

```bash
# Make sure the API is running first (http://localhost:8000)
streamlit run main.py
```

The UI will be available at <http://localhost:8501>

## Configuration

The UI connects to the API at `http://localhost:8000` by default. You can modify the `API_BASE_URL` in `main.py` to point to a different API endpoint.

## Usage

1. Start the FastAPI backend
2. Run the Streamlit app
3. Create a new conversation or select an existing one
4. Start chatting with the AI assistant

## Docker

```bash
docker build -t llm-chat-ui .
docker run -p 8501:8501 llm-chat-ui
```
