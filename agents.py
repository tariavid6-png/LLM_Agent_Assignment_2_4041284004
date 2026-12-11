import asyncio

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_core import CancellationToken
from autogen_ext.models.openai import OpenAIChatCompletionClient
from openai import RateLimitError

from config import Settings
from prompts import AUTHOR_SYSTEM, EDITOR_SYSTEM, STORYTELLER_SYSTEM


def make_model_client(settings: Settings) -> OpenAIChatCompletionClient:
    return OpenAIChatCompletionClient(
        model=settings.model,
        api_key=settings.api_key,
        base_url=settings.base_url,
    )


def build_agents(model_client: OpenAIChatCompletionClient):
    author = AssistantAgent(
        name="Author",
        model_client=model_client,
        system_message=AUTHOR_SYSTEM,
    )
    editor = AssistantAgent(
        name="Editor",
        model_client=model_client,
        system_message=EDITOR_SYSTEM,
    )
    storyteller = AssistantAgent(
        name="Storyteller",
        model_client=model_client,
        system_message=STORYTELLER_SYSTEM,
    )
    return author, editor, storyteller


async def ask(agent: AssistantAgent, prompt: str, max_retries: int = 5) -> str:
    last_error = None
    for attempt in range(max_retries):
        try:
            response = await agent.on_messages(
                [TextMessage(content=prompt, source="user")],
                CancellationToken(),
            )
            content = response.chat_message.content
            return content if isinstance(content, str) else str(content)
        except RateLimitError as error:
            last_error = error
            wait_seconds = 10 * (2 ** attempt)
            print(f"[RateLimit] attempt {attempt + 1}/{max_retries} - waiting {wait_seconds}s ...")
            await asyncio.sleep(wait_seconds)

    raise RuntimeError(
        f"After {max_retries} attempts, request failed due to rate limit."
    ) from last_error
