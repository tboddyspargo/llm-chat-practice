"""
Streamlit UI for the LLM Chat application.
"""

from dataclasses import asdict, dataclass, field
from datetime import datetime
import functools
import os
from typing import Any, Dict, List, Optional

import requests
import streamlit as st  # type: ignore

# Configuration
API_BASE_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="LLM Chat",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
<style>
.chat-message {
    padding: 1rem;
    border-radius: 0.5rem;
    margin-bottom: 1rem;
    display: flex;
    flex-direction: column;
}

.user-message {
    background-color: #e3f2fd;
    margin-left: 2rem;
}

.assistant-message {
    background-color: #f5f5f5;
    margin-right: 2rem;
}

.message-header {
    font-weight: bold;
    font-size: 0.9rem;
    margin-bottom: 0.5rem;
    opacity: 0.7;
}

.message-content {
    font-size: 1rem;
    line-height: 1.5;
}

.conversation-item {
    padding: 0.5rem;
    border-radius: 0.25rem;
    margin-bottom: 0.5rem;
    cursor: pointer;
    border: 1px solid #ddd;
}

.conversation-item:hover {
    background-color: #f0f0f0;
}

.conversation-item.active {
    background-color: #e3f2fd;
    border-color: #2196f3;
}
</style>
""",
    unsafe_allow_html=True,
)


class ChatAPI:
    """API client for the chat service."""

    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url

    def create_conversation(self, title: str = "New Conversation") -> Optional[Dict[str, Any]]:
        """Create a new conversation."""
        try:
            response = requests.post(
                f"{self.base_url}/conversations", params={"title": title}, timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to create conversation: {e}")
            return None

    def list_conversations(self) -> List[Dict[str, Any]]:
        """List all conversations."""
        try:
            response = requests.get(f"{self.base_url}/conversations", timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to list conversations: {e}")
            return []

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific conversation."""
        try:
            response = requests.get(
                f"{self.base_url}/conversations/{conversation_id}", timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to get conversation: {e}")
            return None

    def send_message(self, conversation_id: str, message: str) -> Optional[Dict[str, Any]]:
        """Send a message to a conversation."""
        try:
            response = requests.post(
                f"{self.base_url}/conversations/{conversation_id}/messages",
                json={"message": message},
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to send message: {e}")
            return None

    def health_check(self) -> bool:
        """Check if the API is healthy."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except requests.RequestException:
            return False

@dataclass
class ChatUIConfig:
    """Configuration for the Chat UI."""

    base_url: Optional[str] = field(default_factory=functools.partial(os.getenv, "API_BASE_URL", None))

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

def initialize_session_state(config: ChatUIConfig) -> None:
    """Initialize Streamlit session state."""
    if "api" not in st.session_state:
        st.session_state.api = ChatAPI(**config.to_dict())
    if "current_conversation_id" not in st.session_state:
        st.session_state.current_conversation_id = None

    if "conversations" not in st.session_state:
        st.session_state.conversations = []

    if "current_conversation" not in st.session_state:
        st.session_state.current_conversation = None

    if "message_input" not in st.session_state:
        st.session_state.message_input = ""


def refresh_conversations() -> None:
    """Refresh the conversations list."""
    st.session_state.conversations = st.session_state.api.list_conversations()


def load_conversation(conversation_id: str) -> None:
    """Load a specific conversation."""
    conversation = st.session_state.api.get_conversation(conversation_id)
    if conversation:
        st.session_state.current_conversation = conversation
        st.session_state.current_conversation_id = conversation_id


def create_new_conversation() -> None:
    """Create a new conversation."""
    title = f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    conversation = st.session_state.api.create_conversation(title)
    if conversation:
        st.session_state.current_conversation_id = conversation["id"]
        st.session_state.current_conversation = {
            "id": conversation["id"],
            "title": conversation["title"],
            "messages": [],
            "created_at": conversation["created_at"],
            "updated_at": conversation["created_at"],
        }
        refresh_conversations()
        st.rerun()


def send_message() -> None:
    """Send a message in the current conversation."""
    if not st.session_state.current_conversation_id:
        st.error("Please select or create a conversation first.")
        return

    message = st.session_state.message_input.strip()
    if not message:
        return

    # Clear input immediately
    st.session_state.message_input = ""

    # Send message to API
    with st.spinner("Sending message..."):
        response = st.session_state.api.send_message(
            st.session_state.current_conversation_id, message
        )

    if response:
        # Reload the conversation to get updated messages
        load_conversation(st.session_state.current_conversation_id)
        st.rerun()


def render_message(message: Dict[str, Any], index: int) -> None:
    """Render a single chat message."""
    role = message["role"]
    content = message["content"]
    timestamp = message.get("timestamp", "")

    if timestamp:
        try:
            dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            time_str = dt.strftime("%H:%M")
        except:
            time_str = ""
    else:
        time_str = ""

    if role == "user":
        st.markdown(
            f"""
        <div class="chat-message user-message">
            <div class="message-header">You {time_str}</div>
            <div class="message-content">{content}</div>
        </div>
        """,
            unsafe_allow_html=True,
        )
    elif role == "assistant":
        st.markdown(
            f"""
        <div class="chat-message assistant-message">
            <div class="message-header">Assistant {time_str}</div>
            <div class="message-content">{content}</div>
        </div>
        """,
            unsafe_allow_html=True,
        )


def render_sidebar() -> None:
    """Render the sidebar with conversations."""
    with st.sidebar:
        st.title("🤖 LLM Chat")

        # API status
        if st.session_state.api.health_check():
            st.success("API Connected")
        else:
            st.error("API Disconnected")
            st.stop()

        st.divider()

        # New conversation button
        if st.button("➕ New Conversation", use_container_width=True):
            create_new_conversation()

        # Refresh conversations button
        if st.button("🔄 Refresh", use_container_width=True):
            refresh_conversations()
            st.rerun()

        st.divider()

        # Conversations list
        st.subheader("Conversations")

        if not st.session_state.conversations:
            st.info("No conversations yet. Create one to get started!")
        else:
            for conv in st.session_state.conversations:
                conv_id = conv["id"]
                title = conv["title"]
                message_count = conv["message_count"]

                # Highlight current conversation
                is_current = conv_id == st.session_state.current_conversation_id

                if st.button(
                    f"💬 {title}\n({message_count} messages)",
                    key=f"conv_{conv_id}",
                    use_container_width=True,
                    type="primary" if is_current else "secondary",
                ):
                    load_conversation(conv_id)
                    st.rerun()


def render_main_content() -> None:
    """Render the main chat interface."""
    st.title("💬 Chat Interface")

    if not st.session_state.current_conversation:
        st.info(
            "👈 Select a conversation from the sidebar or create a new one to start chatting!"
        )
        return

    conversation = st.session_state.current_conversation

    # Conversation header
    st.subheader(f"📝 {conversation['title']}")

    # Messages container
    messages_container = st.container()

    with messages_container:
        if not conversation.get("messages"):
            st.info("No messages yet. Send a message to start the conversation!")
        else:
            # Render messages
            for i, message in enumerate(conversation["messages"]):
                render_message(message, i)

    # Message input
    st.divider()

    # Create columns for input and send button
    col1, col2 = st.columns([4, 1])

    with col1:
        st.text_input(
            "Type your message:",
            key="message_input",
            placeholder="Enter your message here...",
            label_visibility="collapsed",
            on_change=None,
        )

    with col2:
        if st.button("📤 Send", use_container_width=True, type="primary"):
            send_message()

    # Also allow Enter key to send (using form)
    with st.form("message_form", clear_on_submit=True):
        message_form_input = st.text_input(
            "Or press Enter to send:",
            placeholder="Type here and press Enter...",
            label_visibility="collapsed",
        )
        if st.form_submit_button("Send", use_container_width=True):
            if message_form_input.strip():
                st.session_state.message_input = message_form_input
                send_message()


def main() -> None:
    """Main application function."""
    config = ChatUIConfig()
    initialize_session_state(config)

    # Load conversations on first run
    if not st.session_state.conversations:
        refresh_conversations()

    # Render UI
    render_sidebar()
    render_main_content()


if __name__ == "__main__":
    main()
