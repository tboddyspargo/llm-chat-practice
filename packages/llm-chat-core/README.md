# LLM Chat Core

Core Python library for the LLM-based agentic chat application.

## Features

- LLM client abstractions
- Agent framework
- Message and conversation models
- Utilities for chat applications

## Installation

```bash
pip install -e .
```

## Usage

```python
from llm_chat_core.agents import ChatAgent
from llm_chat_core.models import Message

agent = ChatAgent()
response = await agent.process_message("Hello, how are you?")
```
