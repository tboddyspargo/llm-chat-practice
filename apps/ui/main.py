"""
Streamlit UI for the LLM Chat application.
"""

import functools
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Optional

import requests
import streamlit as st  # type: ignore

# Page configuration
st.set_page_config(
    page_title="LLM Chat",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Custom CSS with dark mode support
st.markdown(
    """
<style>
:root {
    --user-bg-light: #e3f2fd;
    --user-bg-dark: rgba(33, 150, 243, 0.15);
    --assistant-bg-light: #f5f5f5;
    --assistant-bg-dark: rgba(255, 255, 255, 0.05);
    --border-light: #ddd;
    --border-dark: rgba(255, 255, 255, 0.2);
    --hover-light: #f0f0f0;
    --hover-dark: rgba(255, 255, 255, 0.1);
}

.chat-message {
    padding: 1rem;
    border-radius: 0.5rem;
    margin-bottom: 1rem;
    display: flex;
    flex-direction: column;
    border: 1px solid transparent;
}

.user-message {
    background-color: var(--user-bg-light);
    margin-left: 2rem;
    border-color: rgba(33, 150, 243, 0.2);
}

.assistant-message {
    background-color: var(--assistant-bg-light);
    margin-right: 2rem;
    border-color: var(--border-light);
}

.message-header {
    font-weight: bold;
    font-size: 0.9rem;
    margin-bottom: 0.5rem;
    opacity: 0.8;
    color: inherit;
}

.message-content {
    font-size: 1rem;
    line-height: 1.5;
    color: inherit;
}

.conversation-item {
    padding: 0.5rem;
    border-radius: 0.25rem;
    margin-bottom: 0.5rem;
    cursor: pointer;
    border: 1px solid var(--border-light);
}

.conversation-item:hover {
    background-color: var(--hover-light);
}

.conversation-item.active {
    background-color: var(--user-bg-light);
    border-color: #2196f3;
}

/* Dark mode styles */
@media (prefers-color-scheme: dark) {
    .user-message {
        background-color: var(--user-bg-dark);
        border-color: rgba(33, 150, 243, 0.3);
    }
    
    .assistant-message {
        background-color: var(--assistant-bg-dark);
        border-color: var(--border-dark);
    }
    
    .conversation-item {
        border-color: var(--border-dark);
    }
    
    .conversation-item:hover {
        background-color: var(--hover-dark);
    }
    
    .conversation-item.active {
        background-color: var(--user-bg-dark);
        border-color: #2196f3;
    }
}

/* Streamlit dark theme detection */
.stApp[data-theme="dark"] .user-message {
    background-color: var(--user-bg-dark) !important;
    border-color: rgba(33, 150, 243, 0.3) !important;
}

.stApp[data-theme="dark"] .assistant-message {
    background-color: var(--assistant-bg-dark) !important;
    border-color: var(--border-dark) !important;
}

.stApp[data-theme="dark"] .conversation-item {
    border-color: var(--border-dark) !important;
}

.stApp[data-theme="dark"] .conversation-item:hover {
    background-color: var(--hover-dark) !important;
}

.stApp[data-theme="dark"] .conversation-item.active {
    background-color: var(--user-bg-dark) !important;
    border-color: #2196f3 !important;
}
</style>
""",
    unsafe_allow_html=True,
)


class ChatAPI:
    """API client for the chat service."""

    def __init__(self, base_url: str):
        self.base_url = base_url

    def create_conversation(self, title: str = "New Conversation") -> Optional[dict[str, Any]]:
        """Create a new conversation."""
        try:
            response = requests.post(f"{self.base_url}/conversations", params={"title": title}, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to create conversation: {e}")
            return None

    def list_conversations(self) -> list[dict[str, Any]]:
        """List all conversations."""
        try:
            response = requests.get(f"{self.base_url}/conversations", timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to list conversations: {e}")
            return []

    def get_conversation(self, conversation_id: str) -> Optional[dict[str, Any]]:
        """Get a specific conversation."""
        try:
            response = requests.get(f"{self.base_url}/conversations/{conversation_id}", timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.error(f"Failed to get conversation: {e}")
            return None

    def send_message(self, conversation_id: str, message: str) -> Optional[dict[str, Any]]:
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

    def to_dict(self) -> dict[str, Any]:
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

    if "current_page" not in st.session_state:
        st.session_state.current_page = "home"


def navigate_to_conversation(conversation_id: str) -> None:
    """Navigate to a specific conversation."""
    st.session_state.current_page = "conversation"
    st.session_state.current_conversation_id = conversation_id
    load_conversation(conversation_id)
    st.rerun()


def navigate_to_home() -> None:
    """Navigate to the home page."""
    st.session_state.current_page = "home"
    st.session_state.current_conversation_id = None
    st.session_state.current_conversation = None
    st.rerun()


def render_home_page() -> None:
    """Render the home page with conversation list."""
    st.title("🤖 LLM Chat")
    st.markdown("Welcome to your AI-powered chat assistant!")

    # API status check
    if not st.session_state.api.health_check():
        st.error("❌ Cannot connect to the API server. Please make sure it's running.")
        st.stop()
    else:
        st.success("✅ Connected to API server")

    st.divider()

    # New conversation section
    col1, col2 = st.columns([3, 1])

    with col1:
        st.subheader("Start a New Conversation")
        st.markdown("Create a new chat conversation with the AI assistant.")

    with col2:
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            create_new_conversation()

    st.divider()

    # Conversations list
    st.subheader("Your Conversations")

    if not st.session_state.conversations:
        st.info("📝 No conversations yet. Create your first one above!")
    else:
        # Refresh button
        if st.button("🔄 Refresh Conversations", use_container_width=False):
            refresh_conversations()
            st.rerun()

        st.markdown("Click on any conversation to continue chatting:")

        # Display conversations in a grid
        for i, conv in enumerate(st.session_state.conversations):
            conv_id = conv["id"]
            title = conv["title"]
            message_count = conv["message_count"]

            # Format the last updated time
            try:
                created_at = datetime.fromisoformat(conv.get("created_at", ""))
                time_str = created_at.strftime("%B %d, %Y at %I:%M %p")
            except Exception:
                time_str = "Unknown time"

            # Create a clickable card for each conversation
            with st.container():
                col1, col2 = st.columns([4, 1])

                with col1:
                    if st.button(
                        f"💬 **{title}**\n{message_count} messages • Created {time_str}",
                        key=f"home_conv_{conv_id}",
                        use_container_width=True,
                    ):
                        navigate_to_conversation(conv_id)

                with col2:
                    st.metric("Messages", message_count)

            if i < len(st.session_state.conversations) - 1:
                st.divider()


def render_conversation_page() -> None:
    """Render the conversation page."""
    # Header with back button
    col1, col2 = st.columns([1, 6])

    with col1:
        if st.button("← Home", type="secondary"):
            navigate_to_home()

    with col2:
        if st.session_state.current_conversation:
            st.title(f"💬 {st.session_state.current_conversation['title']}")
        else:
            st.title("💬 Chat")

    if not st.session_state.current_conversation:
        st.error("Conversation not found. Returning to home page...")
        navigate_to_home()
        return

    conversation = st.session_state.current_conversation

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

    # Use a form to enable Enter key submission
    with st.form("message_form", clear_on_submit=True):
        col1, col2 = st.columns([4, 1])

        with col1:
            message_input = st.text_input(
                "Type your message:",
                placeholder="Type your message and press Enter or click Send...",
                label_visibility="collapsed",
            )

        with col2:
            send_clicked = st.form_submit_button("📤 Send", use_container_width=True, type="primary")

        if send_clicked and message_input.strip():
            st.session_state.message_input = message_input
            send_message()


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
        refresh_conversations()
        navigate_to_conversation(conversation["id"])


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
        response = st.session_state.api.send_message(st.session_state.current_conversation_id, message)

    if response:
        # Reload the conversation to get updated messages
        load_conversation(st.session_state.current_conversation_id)
        st.rerun()


def render_message(message: dict[str, Any], index: int) -> None:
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


def main() -> None:
    """Main application function."""
    config = ChatUIConfig()
    initialize_session_state(config)

    # Load conversations on first run
    if not st.session_state.conversations:
        refresh_conversations()

    # Route to appropriate page
    if st.session_state.current_page == "home":
        render_home_page()
    elif st.session_state.current_page == "conversation":
        render_conversation_page()
    else:
        # Default to home page
        st.session_state.current_page = "home"
        render_home_page()


if __name__ == "__main__":
    main()
