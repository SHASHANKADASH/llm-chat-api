import json

import httpx
import streamlit as st

API_URL = "http://localhost:8000"

st.title("Java Coding Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


def stream_chat_response(history: list[dict]):
    current_event = None
    with httpx.Client(timeout=120.0) as client, client.stream(
        "POST", f"{API_URL}/chat/stream", json={"messages": history}
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith("event: "):
                current_event = line.removeprefix("event: ").strip()
            elif line.startswith("data: ") and current_event == "message":
                data = json.loads(line.removeprefix("data:").strip())
                token = data.get("content", "")
                if token:
                    yield token


if prompt := st.chat_input("Ask any java related question...", max_chars=8000, submit_mode="disable"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        full_response = st.write_stream(stream_chat_response(st.session_state.messages))

    st.session_state.messages.append({"role": "assistant", "content": full_response})
