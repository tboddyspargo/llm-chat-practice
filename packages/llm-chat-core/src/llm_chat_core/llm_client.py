"""
LLM client abstraction for interacting with various language models.
"""

import os
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, List, Optional, Protocol

from openai import AsyncStream
from openai.types.chat.chat_completion_chunk import ChatCompletionChunk

from .models import Message


class ChatCompletionMessage(Protocol):
    """Protocol for OpenAI chat completion message."""
    content: Optional[str]


class ChatCompletionChoice(Protocol):
    """Protocol for OpenAI chat completion choice."""
    message: ChatCompletionMessage


class ChatCompletionResponse(Protocol):
    """Protocol for OpenAI chat completion response."""
    choices: List[ChatCompletionChoice]


class ChatCompletionDelta(Protocol):
    """Protocol for OpenAI streaming delta."""
    content: Optional[str]


class ChatCompletionStreamChoice(Protocol):
    """Protocol for OpenAI streaming choice."""
    delta: ChatCompletionDelta


class ChatCompletionStreamChunk(Protocol):
    """Protocol for OpenAI streaming chunk."""
    choices: List[ChatCompletionStreamChoice]


class ChatCompletionMessageParam(Protocol):
    """Protocol for OpenAI message parameters."""
    role: str
    content: str


class LLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def generate_response(
        self,
        messages: List[Message],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> str:
        """Generate a response from the LLM."""
        raise NotImplementedError()

    @abstractmethod
    async def stream_response(
        self,
        messages: List[Message],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream a response from the LLM."""
        # This method should be implemented by subclasses using yield
        # Making this method actually yield to satisfy the async generator requirement
        yield ""  # pragma: no cover
        return  # pragma: no cover


class OpenAIClient(LLMClient):
    """OpenAI API client implementation."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key is required")

    def _format_messages(self, messages: List[Message]) -> List[Any]:
        """Format messages for OpenAI API."""
        return [{"role": msg.role.value, "content": msg.content} for msg in messages]

    async def generate_response(
        self,
        messages: List[Message],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> str:
        """Generate a response using OpenAI API."""
        try:
            import openai
            from typing import cast

            client = openai.AsyncOpenAI(api_key=self.api_key)

            raw_response: ChatCompletionResponse = await client.chat.completions.create(  # type: ignore[assign]
                model=model,
                messages=self._format_messages(messages),
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

            response = cast(ChatCompletionResponse, raw_response)
            return response.choices[0].message.content or ""

        except ImportError:
            raise ImportError("openai package is required for OpenAI client")

    async def stream_response(
        self,
        messages: List[Message],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream a response using OpenAI API."""
        try:
            import openai

            client = openai.AsyncOpenAI(api_key=self.api_key)

            raw_response: AsyncStream[ChatCompletionChunk] = await client.chat.completions.create(
                model=model,
                messages=self._format_messages(messages), 
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs,
            )

            async for chunk in raw_response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except ImportError:
            raise ImportError("openai package is required for OpenAI client")


def create_llm_client(provider: str = "openai", **kwargs: Any) -> LLMClient:
    """Factory function to create LLM clients."""
    if provider.lower() == "openai":
        return OpenAIClient(**kwargs)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")
