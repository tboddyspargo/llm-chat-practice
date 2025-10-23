"""
AI Agent implementations for the chat application.
"""

import logging
import time
from collections.abc import AsyncGenerator
from typing import Any, Callable, Optional

from .llm_client import LLMClient, create_llm_client
from .models import AgentConfig, AgentResponse, Message, MessageRole

logger = logging.getLogger(__name__)

class ChatAgent:
    """A conversational AI agent."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        llm_client: Optional[LLMClient] = None,
        model_version: str = "gpt-5-nano",
        temperature: float = 0.7,
    ):
        self.config = config or AgentConfig(
            name="ChatBot",
            description="A helpful AI assistant",
            system_prompt="You are a helpful AI assistant. Be concise and helpful.",
            model_name=model_version,
            temperature=temperature,
        )
        self.llm_client = llm_client or create_llm_client("openai")

    async def process_message(
        self,
        user_message: str,
        conversation_history: Optional[list[Message]] = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Process a user message and generate a response."""
        start_time = time.time()

        # Prepare message history
        messages: list[Message] = []

        # Add system prompt
        if self.config.system_prompt:
            messages.append(
                Message(role=MessageRole.SYSTEM, content=self.config.system_prompt)
            )

        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history)

        # Add user message
        user_msg = Message(role=MessageRole.USER, content=user_message)
        messages.append(user_msg)

        # Generate response
        try:
            llm_kwargs: dict[str, Any] = {
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "model": self.config.model_name,
            } | kwargs
            response_content = await self.llm_client.generate_response(messages=messages, **llm_kwargs)

            # Create response message
            response_message = Message(
                role=MessageRole.ASSISTANT,
                content=response_content,
                metadata={"agent": self.config.name},
            )

            processing_time = time.time() - start_time

            return AgentResponse(
                message=response_message,
                processing_time=processing_time,
                metadata={"model": self.config.model_name},
            )

        except Exception as e:
            logger.exception("Error during LLM call")
            # Handle errors gracefully
            error_message = Message(
                role=MessageRole.ASSISTANT,
                content=f"I apologize, but I encountered an error: {str(e)}",
                metadata={"agent": self.config.name, "error": True},
            )

            processing_time = time.time() - start_time

            return AgentResponse(
                message=error_message,
                processing_time=processing_time,
                metadata={"error": str(e)},
            )

    async def stream_response(
        self,
        user_message: str,
        conversation_history: Optional[list[Message]] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream a response for real-time display."""
        # Prepare message history (same as process_message)
        messages: list[Message] = []

        if self.config.system_prompt:
            messages.append(
                Message(role=MessageRole.SYSTEM, content=self.config.system_prompt)
            )

        if conversation_history:
            messages.extend(conversation_history)

        messages.append(Message(role=MessageRole.USER, content=user_message))

        # Stream response
        llm_kwargs: dict[str, Any] = {
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "model": self.config.model_name,
        } | kwargs
        async for chunk in self.llm_client.stream_response(messages=messages, **llm_kwargs):
            yield chunk


class ToolUsingAgent(ChatAgent):
    """An agent that can use tools/functions."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        llm_client: Optional[LLMClient] = None,
        tools: Optional[dict[str, Any]] = None,
    ):
        super().__init__(config, llm_client)
        self.tools = tools or {}

    def add_tool(self, name: str, function: Callable[..., Any], description: str):
        """Add a tool/function that the agent can use."""
        self.tools[name] = {"function": function, "description": description}

    async def process_message(
        self,
        user_message: str,
        conversation_history: Optional[list[Message]] = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Process message with tool usage capabilities."""
        # For now, use the base implementation
        # In a full implementation, this would include function calling
        response = await super().process_message(
            user_message, conversation_history, **kwargs
        )

        # Add tool information to metadata
        response.metadata["available_tools"] = list(self.tools.keys())

        return response
