"""
Tests for the core models.
"""

from datetime import datetime
from uuid import UUID

from llm_chat_core.models import AgentResponse, Conversation, Message, MessageRole


def test_message_creation():
    """Test creating a message."""
    msg = Message(role=MessageRole.USER, content="Hello, world!")

    assert msg.role == MessageRole.USER
    assert msg.content == "Hello, world!"
    assert isinstance(msg.id, UUID)
    assert isinstance(msg.timestamp, datetime)


def test_conversation_creation():
    """Test creating a conversation."""
    conv = Conversation(title="Test Chat")

    assert conv.title == "Test Chat"
    assert len(conv.messages) == 0
    assert isinstance(conv.id, UUID)


def test_conversation_add_message():
    """Test adding messages to a conversation."""
    conv = Conversation()
    msg = Message(role=MessageRole.USER, content="Hello")

    conv.add_message(msg)

    assert len(conv.messages) == 1
    assert conv.messages[0] == msg


def test_conversation_get_context():
    """Test getting conversation context."""
    conv = Conversation()

    # Add multiple messages
    for i in range(5):
        msg = Message(role=MessageRole.USER, content=f"Message {i}")
        conv.add_message(msg)

    # Test unlimited context
    context = conv.get_context()
    assert len(context) == 5

    # Test limited context
    context = conv.get_context(limit=3)
    assert len(context) == 3
    assert context[0].content == "Message 2"


def test_agent_response_creation():
    """Test creating an agent response."""
    msg = Message(role=MessageRole.ASSISTANT, content="Hi there!")
    response = AgentResponse(
        message=msg,
        thinking="The user greeted me, I should respond politely.",
        processing_time=0.5,
    )

    assert response.message == msg
    assert response.thinking == "The user greeted me, I should respond politely."
    assert response.processing_time == 0.5
