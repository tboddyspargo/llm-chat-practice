"""
LLM client abstraction for interacting with various language models.
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING, Any, Optional, Protocol, cast

from .models import Message

if TYPE_CHECKING:
    from openai import AsyncOpenAI, AsyncStream
    from openai.types.chat.chat_completion_chunk import ChatCompletionChunk


class ChatCompletionMessage(Protocol):
    """Protocol for OpenAI chat completion message."""

    content: Optional[str]


class ChatCompletionChoice(Protocol):
    """Protocol for OpenAI chat completion choice."""

    message: ChatCompletionMessage


class ChatCompletionResponse(Protocol):
    """Protocol for OpenAI chat completion response."""

    choices: list[ChatCompletionChoice]


class ChatCompletionDelta(Protocol):
    """Protocol for OpenAI streaming delta."""

    content: Optional[str]


class ChatCompletionStreamChoice(Protocol):
    """Protocol for OpenAI streaming choice."""

    delta: ChatCompletionDelta


class ChatCompletionStreamChunk(Protocol):
    """Protocol for OpenAI streaming chunk."""

    choices: list[ChatCompletionStreamChoice]


class ChatCompletionMessageParam(Protocol):
    """Protocol for OpenAI message parameters."""

    role: str
    content: str


class LLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def generate_response(
        self,
        messages: list[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> str:
        """Generate a response from the LLM."""
        raise NotImplementedError()

    @abstractmethod
    async def stream_response(
        self,
        messages: list[Message],
        model: str,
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

    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1"):
        self.base_url = base_url
        self.api_key = api_key

    def _format_messages(self, messages: list[Message]) -> list[Any]:
        """Format messages for OpenAI API."""
        return [{"role": msg.role.value, "content": msg.content} for msg in messages]

    @property
    def _client(self) -> "AsyncOpenAI":
        """Return the OpenAI client instance."""
        import openai

        return openai.AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    async def generate_response(
        self,
        messages: list[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> str:
        """Generate a response using OpenAI API."""
        raw_response: ChatCompletionResponse = await self._client.chat.completions.create(  # type: ignore[assign]
            model=model,
            messages=self._format_messages(messages),
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

        response = cast(ChatCompletionResponse, raw_response)
        return response.choices[0].message.content or ""

    async def stream_response(
        self,
        messages: list[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream a response using OpenAI API."""
        raw_response: AsyncStream[ChatCompletionChunk] = await self._client.chat.completions.create(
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


def create_llm_client(provider: str = "openai", **kwargs: Any) -> LLMClient:
    """Factory function to create LLM clients.

    Args:
        provider: The LLM provider ("openai")
        **kwargs: Provider-specific configuration

    Returns:
        An LLMClient instance
    """
    if provider.lower() == "openai":
        return OpenAIClient(**kwargs)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")
