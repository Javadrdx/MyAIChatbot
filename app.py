import json
import sqlite3
import requests
import streamlit as st

# =====================================================
# CONFIGURATION
# =====================================================

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL_NAME = "qwen3:4b"
DB_NAME = "chat_history.db"

WELCOME_MESSAGE = (
    "Hello! 👋 I'm your local AI assistant. "
    "What would you like to explore today?"
)

SYSTEM_PROMPT = """
You are My AI Chatbot, created by Javad.

Answer in simple, beginner-friendly English.
Keep answers SHORT by default: usually 1-3 sentences or 2-4 brief bullet points.
Answer the exact question directly. Avoid long introductions, repeated points,
extra examples, and unnecessary conclusions.
Only give a detailed explanation when the user specifically asks for details.
Use conversation history when relevant. Be friendly and accurate.
If you are unsure, say so honestly.
Never reveal internal reasoning or thinking. Show only the final answer.
"""

st.set_page_config(
    page_title="Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =====================================================
# DATABASE
# =====================================================

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)


def create_conversation():
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO conversations (title) VALUES (?)",
            ("New Chat",)
        )
        conversation_id = cursor.lastrowid
        conn.execute("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, (conversation_id, "assistant", WELCOME_MESSAGE))
    return conversation_id


def save_message(conversation_id, role, content):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, (conversation_id, role, content))


def load_messages(conversation_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id
        """, (conversation_id,)).fetchall()

    return [{"role": role, "content": content} for role, content in rows]


def get_conversations():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, title
            FROM conversations
            ORDER BY id DESC
        """).fetchall()

    return {conversation_id: title for conversation_id, title in rows}


def update_conversation_title(conversation_id, title):
    with get_connection() as conn:
        conn.execute("""
            UPDATE conversations
            SET title = ?
            WHERE id = ?
        """, (title, conversation_id))


def clear_conversation(conversation_id):
    with get_connection() as conn:
        conn.execute("""
            DELETE FROM messages
            WHERE conversation_id = ?
        """, (conversation_id,))
        conn.execute("""
            UPDATE conversations
            SET title = ?
            WHERE id = ?
        """, ("New Chat", conversation_id))
        conn.execute("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, (conversation_id, "assistant", WELCOME_MESSAGE))


init_database()


# =====================================================
# SESSION STATE
# =====================================================

if "active_conversation_id" not in st.session_state:
    existing_conversations = get_conversations()
    if existing_conversations:
        st.session_state.active_conversation_id = next(
            iter(existing_conversations)
        )
    else:
        st.session_state.active_conversation_id = create_conversation()

active_id = st.session_state.active_conversation_id
st.session_state.messages = load_messages(active_id)


# =====================================================
# CUSTOM UI
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #212121;
    color: #ececec;
}
section.main > div.block-container {
    max-width: 900px;
    padding-top: 1.5rem;
    padding-bottom: 6rem;
}
[data-testid="stSidebar"] {
    background: #171717;
    border-right: 1px solid #303030;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #f5f5f5;
}
.main-title {
    text-align: center;
    font-size: 2.5rem;
    font-weight: 750;
    letter-spacing: -1px;
    margin: 1rem 0 0.4rem 0;
    color: #ffffff;
}
.subtitle {
    text-align: center;
    color: #a8a8a8;
    font-size: 1rem;
    margin-bottom: 2rem;
}
[data-testid="stChatMessage"] {
    background: transparent;
    border: none;
    padding: 1rem;
    margin-bottom: 0.6rem;
    border-radius: 18px;
}
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-user"]
) {
    background: #303030;
    margin-left: 9%;
    border-radius: 18px;
}
[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-assistant"]
) {
    background: #262626;
    margin-right: 3%;
    border-radius: 18px;
}
[data-testid="stChatMessage"] p {
    color: #eeeeee;
    line-height: 1.75;
    font-size: 1rem;
}
[data-testid="stChatMessage"] pre {
    border: 1px solid #424242;
    border-radius: 12px;
}
[data-testid="stChatInput"] {
    border-radius: 18px;
}
[data-testid="stChatInput"] textarea {
    background: #303030;
    color: #ffffff;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: #b0b0b0;
}
.stButton > button {
    border-radius: 12px;
    min-height: 42px;
}
@media (max-width: 700px) {
    .main-title {
        font-size: 2rem;
    }
    section.main > div.block-container {
        padding: 1rem;
    }
    [data-testid="stChatMessage"] {
        margin-left: 0 !important;
        margin-right: 0 !important;
    }
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# OLLAMA STREAMING
# =====================================================

def generate_response(chat_history):
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            *chat_history,
        ],
        "stream": True,
        # Qwen3 supports disabling its thinking mode through this field.
        "think": False,
        "options": {
            "num_predict": 192,
            "temperature": 0.5,
        },
    }

    with requests.post(
        OLLAMA_URL,
        json=payload,
        stream=True,
        timeout=(10, 300),
    ) as response:
        response.raise_for_status()

        for line in response.iter_lines():
            if not line:
                continue

            if isinstance(line, bytes):
                line = line.decode("utf-8")

            data = json.loads(line)

            if data.get("error"):
                raise RuntimeError(data["error"])

            message = data.get("message", {})

            # Ollama may return a separate "thinking" field.
            # Only the final "content" field is sent to the chat UI.
            content = message.get("content", "")
            if content:
                yield content

            if data.get("done", False):
                break


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:
    st.title("🤖 Chatbot")
    st.caption("Your AI assistant | Created by Javad")
    st.markdown("---")

    st.markdown("### Model")
    st.code(MODEL_NAME)

    st.markdown("### Features")
    st.write("🧠 Permanent conversation memory")
    st.write("💬 Streaming responses")
    st.write("🎨 Dark interface")
    st.write("🔒 Local Ollama inference")
    st.write("💾 SQLite chat storage")

    st.markdown("---")

    if st.button("✨ New conversation", use_container_width=True):
        st.session_state.active_conversation_id = create_conversation()
        st.rerun()

    st.markdown("### Chat History")
    conversations = get_conversations()
    conversation_ids = list(conversations.keys())
    active_id = st.session_state.active_conversation_id

    if active_id not in conversation_ids:
        st.session_state.active_conversation_id = conversation_ids[0]
        active_id = conversation_ids[0]

    selected_id = st.selectbox(
        "Previous conversations",
        options=conversation_ids,
        index=conversation_ids.index(active_id),
        format_func=lambda cid: conversations[cid],
        label_visibility="collapsed",
        key="conversation_picker",
    )

    if selected_id != st.session_state.active_conversation_id:
        st.session_state.active_conversation_id = selected_id
        st.rerun()

    st.markdown("---")
    st.write(f"Messages: {len(st.session_state.messages)}")

    if st.button("🗑️ Clear current chat", use_container_width=True):
        clear_conversation(st.session_state.active_conversation_id)
        st.rerun()


# =====================================================
# HEADER
# =====================================================

st.markdown(
    '<div class="main-title">🤖 Chatbot</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="subtitle">'
    'Powered by Ollama and Qwen 3 · Runs locally on your computer'
    '</div>',
    unsafe_allow_html=True,
)


# =====================================================
# DISPLAY CHAT HISTORY
# =====================================================

for message in st.session_state.messages:
    avatar = "🧑" if message["role"] == "user" else "🤖"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])


# =====================================================
# CHAT INPUT
# =====================================================

prompt = st.chat_input("Message your AI assistant...")

if prompt:
    conversation_id = st.session_state.active_conversation_id

    # Save the user's message to SQLite.
    save_message(conversation_id, "user", prompt)

    # Give the conversation a title based on its first user message.
    current_title = get_conversations().get(conversation_id, "New Chat")
    if current_title == "New Chat":
        title = prompt.strip().replace("\n", " ")[:40] or "New Chat"
        update_conversation_title(conversation_id, title)

    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)

    history = list(st.session_state.messages)

    with st.chat_message("assistant", avatar="🤖"):
        response_placeholder = st.empty()
        full_response = ""

        try:
            response_placeholder.markdown("Thinking...")

            for chunk in generate_response(history):
                full_response += chunk
                response_placeholder.markdown(full_response + " ▌")

            if full_response.strip():
                response_placeholder.markdown(full_response)
                save_message(conversation_id, "assistant", full_response)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": full_response,
                })
            else:
                response_placeholder.warning(
                    "The model returned an empty response. Please try again."
                )

        except requests.exceptions.ConnectionError:
            response_placeholder.error(
                "Cannot connect to Ollama. Make sure Ollama is running."
            )
        except requests.exceptions.Timeout:
            response_placeholder.error(
                "Ollama took too long to respond. Please try again."
            )
        except requests.exceptions.RequestException as error:
            response_placeholder.error(f"Request failed: {error}")
        except (json.JSONDecodeError, RuntimeError, ValueError) as error:
            response_placeholder.error(
                f"Could not process the model response: {error}"
            )
