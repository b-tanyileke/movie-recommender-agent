import requests
import streamlit as st

try:
    from src.settings import API_REQUEST_TIMEOUT, STREAMLIT_API_URL
except ModuleNotFoundError:
    # Allows running streamlit from the project root or from inside src/.
    from settings import API_REQUEST_TIMEOUT, STREAMLIT_API_URL


st.set_page_config(page_title="AI Movie Concierge", page_icon="🎬")

st.title("🎬 AI Movie Concierge")
st.markdown("Your personalized guide to the world of cinema.")
st.caption(f"Backend: {STREAMLIT_API_URL}")

with st.sidebar:
    st.header("Account")
    user_id = st.text_input("Enter your name to log in:", value="Guest").strip().replace(" ", "_")
    if st.button("Clear Chat History"):
        st.session_state.messages = []

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("What are we watching tonight?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = requests.post(
                    STREAMLIT_API_URL,
                    json={"user_id": user_id, "message": prompt},
                    timeout=API_REQUEST_TIMEOUT,
                )

                if response.status_code == 200:
                    agent_response = response.json().get("response", "No response received.")
                    st.markdown(agent_response)
                    st.session_state.messages.append({"role": "assistant", "content": agent_response})
                else:
                    st.error(f"Error: {response.status_code} - {response.text}")

            except requests.RequestException as e:
                st.error(f"Failed to connect to backend: {e}")
