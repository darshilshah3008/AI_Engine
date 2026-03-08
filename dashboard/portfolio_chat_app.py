from __future__ import annotations

import requests
import streamlit as st


st.set_page_config(page_title="Portfolio AI Copilot", page_icon="📈", layout="wide")
st.title("📈 Portfolio AI Copilot")

api_url = st.sidebar.text_input("API Base URL", value="http://localhost:8000")
selected_model = st.sidebar.selectbox("LLM Model", ["gpt-4o", "claude-3-5-sonnet"], index=0)

st.markdown("This chat is grounded on the latest portfolio synced from Google Sheets via n8n.")

try:
    context_resp = requests.get(f"{api_url}/portfolio/context", timeout=10)
    if context_resp.ok:
        context = context_resp.json()
        st.success(f"Portfolio synced at: {context.get('synced_at')}")
        st.dataframe(context.get("analysis", []), use_container_width=True)
    else:
        st.warning("No portfolio context found yet. Trigger n8n sync first.")
except requests.RequestException:
    st.warning("Unable to reach API server. Start FastAPI and retry.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("Ask about concentration risk, valuation, or what to trim/add...")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    try:
        response = requests.post(
            f"{api_url}/chat",
            json={"question": question, "model": selected_model},
            timeout=90,
        )
        response.raise_for_status()
        answer = response.json().get("answer", "No answer returned.")
    except requests.RequestException as exc:
        answer = f"API error: {exc}"

    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.write(answer)
