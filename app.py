from uuid import uuid4

import streamlit as st
from providers import ModelError, read_stream

st.set_page_config(page_title="Chat Studio", page_icon="💬", layout="centered")

MAX_CHATS = 15
MAX_TURNS = 20
MAX_PROMPT = 4000
CONTEXT_CHARS = 8000

def new_chat():
    if len(st.session_state.chats) >= MAX_CHATS:
        return
    chat_id = str(uuid4())
    st.session_state.chats[chat_id] = {"title": "New chat", "messages": []}
    st.session_state.active_chat = chat_id

def choose_chat(chat_id):
    st.session_state.active_chat = chat_id

def remove_chat():
    del st.session_state.chats[st.session_state.active_chat]
    if st.session_state.chats:
        st.session_state.active_chat = next(reversed(st.session_state.chats))
    else:
        new_chat()

def limited_context(messages):
    # Keep complete prior user/assistant pairs, followed by the latest prompt.
    current = messages[-1]
    remaining = CONTEXT_CHARS - len(current["content"])
    pairs = list(zip(messages[:-1:2], messages[1:-1:2]))
    tail = []
    for user, reply in reversed(pairs[-6:]):
        cost = len(user["content"]) + len(reply["content"])
        if cost > remaining:
            break
        remaining -= cost
        tail[0:0] = [user, reply]
    return tail + [current]

if "chats" not in st.session_state:
    st.session_state.chats = {}
    new_chat()

with st.sidebar:
    st.title("Chat Studio")
    st.button("＋ New chat", on_click=new_chat, type="primary",
              disabled=len(st.session_state.chats) >= MAX_CHATS)
    st.caption("Chat history • this browser session only")
    for cid, item in reversed(list(st.session_state.chats.items())):
        st.button(item["title"], key=f"history_{cid}", on_click=choose_chat,
                  args=(cid,), type="secondary", use_container_width=True)
    st.divider()
    provider = "OpenAI"
    model = st.text_input("OpenAI model", value="gpt-4.1-mini").strip()
    key = st.text_input("Your OpenAI API key", type="password", max_chars=512,
                        help="Used in this session to send requests to the OpenAI API.")
    st.caption("Bring your own key. Requests run on this Streamlit host and go to OpenAI. Usage can be billed to your API account.")
    st.caption("For private or sensitive conversations, use the local Ollama version instead.")
    st.button("Delete this chat", on_click=remove_chat)

chat = st.session_state.chats[st.session_state.active_chat]
messages = chat["messages"]
st.title(chat["title"] if messages else "What are we working on?")
if not messages:
    st.write("Ask a question, practice an interview, or work through a coding problem.")
    st.caption("Chat Studio is an independent demo, not ChatGPT.")

for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if messages:
    transcript = "\n\n".join(f"**{m['role'].capitalize()}**\n\n{m['content']}" for m in messages)
    st.download_button("Download conversation", transcript, "chat-studio.md", mime="text/markdown")

at_limit = len(messages) // 2 >= MAX_TURNS
if at_limit:
    st.info("This chat has reached its turn limit. Start a new chat to continue.")
if prompt := st.chat_input("Message Chat Studio", max_chars=MAX_PROMPT, disabled=at_limit):
    prompt = prompt.strip()
    if not prompt:
        st.stop()
    if not model:
        st.error("Enter a model name in the sidebar.")
        st.stop()
    if provider == "OpenAI" and not key:
        st.error("Enter an OpenAI API key or valid app access code in the sidebar.")
        st.stop()
    user_message = {"role": "user", "content": prompt}
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Waiting for the model…"):
                answer = st.write_stream(read_stream(provider, model,
                                                      limited_context(messages + [user_message]), key))
            if not isinstance(answer, str) or not answer.strip():
                raise ModelError("The model returned no text. Try another prompt.")
        except ModelError as exc:
            st.error(str(exc))
        else:
            if not messages:
                title = " ".join(prompt.split())
                chat["title"] = title[:36] + ("…" if len(title) > 36 else "")
            messages.extend([user_message, {"role": "assistant", "content": answer}])
            st.rerun()
