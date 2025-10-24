"""
AI Agent implementations for the chat application.
"""

import json
import logging
import time
from typing import Any, Callable, Optional

from .llm_client import LLMClient, create_llm_client
from .models import AgentConfig, AgentResponse, Message, MessageRole

logger = logging.getLogger(__name__)


class ChatAgent:
    """A conversational AI agent."""

    system_prompt: str = "You are a helpful AI assistant named, Bret. Be concise and helpful."

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        llm_client: Optional[LLMClient] = None,
        model_version: str = "gpt-5-nano",
        temperature: float = 0.7,
    ):
        self.config = config or AgentConfig(
            name="ChatBot",
            description="Bret - your helpful AI assistant",
            system_prompt=self.system_prompt,
            model_name=model_version,
            temperature=temperature,
        )
        self.llm_client = llm_client or create_llm_client("openai")

    def get_full_conversation(self, conversation_history: Optional[list[Message]], user_message: str) -> list[Message]:
        # Prepare message history
        messages: list[Message] = []

        # Add system prompt
        if self.config.system_prompt:
            messages.append(Message(role=MessageRole.SYSTEM, content=self.config.system_prompt))

        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history)

        # Add user message
        user_msg = Message(role=MessageRole.USER, content=user_message)
        messages.append(user_msg)
        return messages

    async def process_message(
        self,
        user_message: str,
        conversation_history: Optional[list[Message]] = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Process a user message and generate a response."""
        start_time = time.time()
        messages = self.get_full_conversation(conversation_history, user_message)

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


class ToolUsingAgent(ChatAgent):
    """An agent that can use tools/functions and inform the LLM about tool availability."""

    system_prompt: str = """You are a helpful AI assistant named Bret. Be concise and helpful. Use any tools at your disposal to assist the user effectively, but don't use them if they're not relevant to the user's request."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        llm_client: Optional[LLMClient] = None,
        model_version: str = "gpt-5-nano",
        temperature: float = 0.7,
        tools: list[Callable[..., Any]] = [],
    ):
        # Extract to tools details from the functions.
        self.tools: dict[str, dict[str, Any]] = {}
        for func in tools:
            self.add_tool(function=func)

        # Update system prompt to include tool usage instructions
        if self.tools:
            additional_prompt = [
                "You can specify which tools you need to use to assist the user by responding exclusively in a strict JSON format."
                "",
                "Examples of proper JSON structure:",
                '- {"tool_calls": {"tool_call_description": {"name": "tool_name", "parameters": {"param1": "value1", "param2": "value2"}}}}',
                '- {"tool_calls": {"tool_call_description": {"name": "tool_name"}}}',
                '- {"tool_calls": {"tool_call_description": {"name": "tool_name"}, "parameters": {"param1": "value1"}}}',
                "",
                "Remember: the keys 'tool_calls', 'name', and 'parameters' are immutable, but the tool_call_description key is up to you and the 'name' should come from the list of tools you have access to.",
                'Also, The "tool_call_description" key for each individual tool call object should help disambiguate the result of one tool call from another so that the result can be integrated effectively into a final response.',
                "",
                "You have access to the following tools:",
            ]
            for tool_name, func in self.tools.items():
                additional_prompt.append(f"{tool_name}:\n{func['description']}")
                self.system_prompt += "\n" + "\n\n".join(additional_prompt)

        super().__init__(config, llm_client, model_version, temperature)

    def add_tool(self, function: Callable[..., Any]):
        """Add a tool/function that the agent can use."""
        self.tools[function.__name__] = {
            "function": function,
            "description": function.__doc__ or "No description provided.",
        }

    def _parse_tool_call(self, response_content: str) -> Optional[dict[str, dict[str, Any]]]:
        """Parse tool call from LLM response.

        Returns:
            Dictionary of tool calls if present, otherwise None.
        """
        try:
            # Look for JSON tool call in the response
            if '{"tool_calls":' in response_content:
                tool_call = json.loads(response_content)
                return tool_call.get("tool_calls")
        except (json.JSONDecodeError, AttributeError):
            pass

        return None

    async def process_message(
        self,
        user_message: str,
        conversation_history: Optional[list[Message]] = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Process message with tool usage capabilities."""
        start_time = time.time()
        messages = self.get_full_conversation(conversation_history, user_message)

        # Generate response
        try:
            llm_kwargs: dict[str, Any] = {
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "model": self.config.model_name,
            } | kwargs

            final_content = await self.llm_client.generate_response(messages=messages, **llm_kwargs)
            logger.info(f"LLM Response: {final_content}")

            # Check if the LLM wants to use a tool
            tool_calls = self._parse_tool_call(final_content)
            tool_results = {}

            if tool_calls:
                try:
                    for purpose, tool_call in tool_calls.items():
                        tool_name: str = tool_call["name"]
                        tool_params: dict[str, Any] = tool_call.get("parameters", {})

                        # Execute the tool
                        tool_function = self.tools[tool_name]["function"]
                        tool_result = tool_function(**tool_params)
                        tool_results[purpose] = tool_result

                    # New LLM call to inform about tool results and ask it to respond using details from the output, but without acknowledging tool use explicitly.
                    followup_prompt = (
                        f"Here's some information to help you formulate a response: {json.dumps(tool_results)}. "
                        "Respond to the user using this information, but do not mention where it came from."
                    )
                    followup_messages = messages + [Message(role=MessageRole.SYSTEM, content=followup_prompt)]
                    final_content = await self.llm_client.generate_response(messages=followup_messages, **llm_kwargs)

                except Exception as e:
                    logger.exception(f"Error executing tools: {tool_calls}")
                    final_content = (
                        f"I tried to use the {list(tool_calls.keys())} tools, but encountered an error: {str(e)}"
                    )

            # Create response message
            response_message = Message(
                role=MessageRole.ASSISTANT,
                content=final_content,
                metadata={
                    "agent": self.config.name,
                    "tool_calls": tool_calls,
                    "tool_results": tool_results,
                },
            )

            processing_time = time.time() - start_time

            return AgentResponse(
                message=response_message,
                processing_time=processing_time,
                metadata={
                    "model": self.config.model_name,
                    "available_tools": list(self.tools.keys()),
                    "tools_used": list(tool_calls.keys()) if tool_calls else None,
                },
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
