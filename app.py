"""Chat Studio: hosted by default; add -- --local for laptop Ollama."""
import sys
from uuid import uuid4

import streamlit as st
from providers import ModelError, read_stream

local = "--local" in sys.argv[1:]
engines = {
    "Ollama": ("Ollama · Local", "qwen2.5:3b", "On this computer · No API key"),
    "Ollama Cloud": ("Ollama · Cloud", "gemma4:31b", "Ollama’s servers · Own API key"),
    "OpenAI": ("OpenAI", "gpt-4.1-mini", "OpenAI’s servers · Own API key"),
}
st.set_page_config(page_title="Chat Studio", page_icon="✦", layout="centered")
st.html("""
<style>
.stApp{background:#10161f;color:#f0f3fa}
[data-testid="stSidebar"]{background:#151e2a;border-right:1px solid #2a3949}
[data-testid="stSidebar"] *,[data-testid="stMainBlockContainer"]{color-scheme:dark}
.stApp h1,.stApp h2,.stApp h3,.stApp label,.stApp p{color:#edf3fc}
[data-testid="stCaptionContainer"] p{color:#a8bacf}
[data-testid="stMainBlockContainer"]{max-width:56rem;padding-top:4rem}
[data-testid="stChatMessage"]{border-radius:1rem;border:1px solid #26384b;padding:1rem;margin-bottom:.6rem}
.cs-hero{padding:clamp(1.25rem,5vw,2.7rem);border:1px solid #344c66;border-radius:1.3rem;background:radial-gradient(ellipse at right top,#263f53,#172536 57%,#182032)}
.cs-hero .eyebrow{color:#97e6c8;font-size:.85rem;letter-spacing:.11em;text-transform:uppercase;font-weight:700}
.cs-hero h1{font-size:clamp(2.05rem,6vw,3.35rem);line-height:1.06;letter-spacing:-.035em;margin:.5rem 0}
.cs-hero p{max-width:42ch;margin:0;color:#c7d4e5}
@media(max-width:650px){[data-testid="stMainBlockContainer"]{padding-top:2.4rem}}
</style>
""")

def new_chat(provider=None):
    if len(st.session_state.chats) >= 18:
        return
    cid = str(uuid4())
    st.session_state.chats[cid] = {
        "title": "New conversation", "messages": [],
        "provider": provider or st.session_state.engine,
    }
    st.session_state.current = cid

def switch_engine():
    selected = st.session_state.engine
    existing = [cid for cid, c in st.session_state.chats.items() if c["provider"] == selected]
    if existing:
        st.session_state.current = existing[-1]
    else:
        new_chat(selected)

def open_chat(cid):
    st.session_state.current = cid
    st.session_state.engine = st.session_state.chats[cid]["provider"]

def delete_chat():
    del st.session_state.chats[st.session_state.current]
    if st.session_state.chats:
        open_chat(next(reversed(st.session_state.chats)))
    else:
        new_chat()

if "chats" not in st.session_state:
    st.session_state.chats = {}
    st.session_state.engine = "Ollama" if local else "OpenAI"
    new_chat()

def context(messages):
    current = messages[-1]
    budget = 8000 - len(current["content"])
    tail = []
    for user, answer in reversed(list(zip(messages[:-1:2], messages[1:-1:2]))[-6:]):
        cost = len(user["content"]) + len(answer["content"])
        if cost > budget:
            break
        budget -= cost
        tail[0:0] = [user, answer]
    return tail + [current]

with st.sidebar:
    st.title("Chat Studio")
    st.caption("LOCAL WORKSPACE" if local else "PUBLIC DEMO")
    st.button("＋ New chat", on_click=new_chat, type="primary",
              disabled=len(st.session_state.chats) >= 18, use_container_width=True)
    st.divider()
    st.selectbox("Model provider", list(engines), format_func=lambda x: engines[x][0],
                 key="engine", on_change=switch_engine)
    provider = st.session_state.engine
    label, default_model, privacy = engines[provider]
    unavailable = provider == "Ollama" and not local
    model = st.text_input("Model", value=default_model, key=f"model_{provider}",
                          max_chars=100, disabled=unavailable).strip()
    key = ""
    if provider != "Ollama":
        key = st.text_input(f"{provider} API key", type="password", max_chars=512,
                            key=f"key_{provider}", help="Not saved by the app. Usage is on your own provider account.")
    st.caption(privacy)
    st.divider()
    st.caption("CONVERSATIONS · THIS SESSION")
    for cid, item in reversed(list(st.session_state.chats.items())):
        st.button(f"{item['title']} · {engines[item['provider']][0]}", key=f"open_{cid}",
                  on_click=open_chat, args=(cid,), use_container_width=True)
    st.button("Delete this chat", on_click=delete_chat)

chat = st.session_state.chats[st.session_state.current]
messages = chat["messages"]
usable = not unavailable and chat["provider"] == provider

if not messages:
    st.html("""
<div class="cs-hero">
  <div class="eyebrow">Chat Studio</div>
  <h1>What are we working on?</h1>
  <p>Think through a problem, practise for an interview, or learn something new.</p>
</div>
""")
else:
    st.title(chat["title"])
st.caption(f"{label}  •  {privacy}")
if unavailable:
    st.info("This public site cannot reach Ollama on your laptop. Choose Ollama Cloud to chat here with your own Ollama key, or use the local command below.")
    st.code(r".\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 -- --local", language="powershell")
elif not usable:
    st.warning("This conversation belongs to another provider. Delete a chat if the history is full, then start a new one.")
elif provider != "Ollama" and not key:
    st.info(f"Enter your own {provider} API key in the sidebar to start chatting. Never put it in a chat message.")
st.caption("Switching providers keeps their conversations separate. Cloud providers receive the context for their own chats.")

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if messages:
    export = "\n\n".join(f"**{m['role'].capitalize()}**\n\n{m['content']}" for m in messages)
    st.download_button("Export conversation", export, "chat-studio.md", mime="text/markdown")

at_limit = len(messages) >= 40
if at_limit:
    st.info("This chat reached its turn limit. Start a new conversation.")
if query := st.chat_input("Message Chat Studio", max_chars=4000, disabled=not usable or at_limit):
    query = query.strip()
    if not query:
        st.stop()
    if not model:
        st.error("Enter a model name in the sidebar.")
        st.stop()
    if provider != "Ollama" and not key:
        st.error(f"Enter your {provider} API key in the sidebar.")
        st.stop()

    if provider == "Ollama" and (model.endswith("-cloud") or model.endswith(":cloud")):
        st.error("Choose an installed local model, or select Ollama Cloud for cloud models.")
        st.stop()
    user = {"role": "user", "content": query}
    with st.chat_message("user"):
        st.markdown(query)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Waiting for the model…"):
                answer = st.write_stream(read_stream(provider, model, context(messages + [user]), key))
            if not isinstance(answer, str) or not answer.strip():
                raise ModelError("The model returned no text. Try a different prompt.")
        except ModelError as error:
            st.error(str(error))
        else:
            if not messages:
                title = " ".join(query.split())
                chat["title"] = title[:34] + ("…" if len(title) > 34 else "")
            messages.extend([user, {"role": "assistant", "content": answer}])
            st.rerun()
