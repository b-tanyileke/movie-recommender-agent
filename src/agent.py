"""Initialize the ReAct agent and define agent behavior."""

import asyncio

from llama_index.core.agent.workflow import ReActAgent
from llama_index.core.tools import FunctionTool
from llama_index.core.workflow import Context
from llama_index.llms.ollama import Ollama

from memory.dynamodb import get_user_profile_context, update_user_preferences
from src.prompts import SYSTEM_PROMPT
from src.settings import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_REQUEST_TIMEOUT
from src.telemetry import start_telemetry
from tools.tmdb_tool import tmdb_discover_tool, tmdb_search_tool


def create_agent(user_id: str):
    """Initialize ReAct agent with user specific context."""
    llm = Ollama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        request_timeout=OLLAMA_REQUEST_TIMEOUT,
    )

    def sync_prefs(text: str) -> str:
        return update_user_preferences(user_id=user_id, new_preferences=text)

    bound_update_tool = FunctionTool.from_defaults(
        fn=sync_prefs,
        name="update_user_preferences",
        description="Updates the user's movie preferences. "
        "Use ONLY when the user EXPLICITLY states a preference in their CURRENT message. "
        "You must be able to quote the exact user phrase that supports the update. "
        "NEVER use this to guess or assume the user likes a recommendation.",
    )

    user_context = get_user_profile_context(user_id)
    dynamic_system_prompt = f"{SYSTEM_PROMPT}\n\n--- USER PROFILE ---\n{user_context}"

    agent = ReActAgent(
        tools=[tmdb_discover_tool, tmdb_search_tool, bound_update_tool],
        llm=llm,
        system_prompt=dynamic_system_prompt,
        verbose=True,
    )

    return agent


async def main():
    """Asynchronous main loop for the agent."""
    start_telemetry()
    print("🎬 Welcome to the AI Movie Concierge!")

    user_name = input("Please enter your name to log in: ").strip()
    recommender_agent = create_agent(user_name)
    ctx = Context(recommender_agent)

    print(f"\nAgent initialized for {user_name}. Type 'exit' to quit.\n")

    while True:
        user_input = input(f"{user_name}: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        response = await recommender_agent.run(user_msg=user_input, ctx=ctx)
        print(f"\nAgent: {response}\n")


if __name__ == "__main__":
    asyncio.run(main())
