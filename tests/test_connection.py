import asyncio

from autogen_core.models import UserMessage
from autogen_ext.models.openai import OpenAIChatCompletionClient

from config import get_settings


async def main():
    settings = get_settings()
    client = OpenAIChatCompletionClient(
        model=settings.model,
        api_key=settings.api_key,
        base_url=settings.base_url,
    )

    try:
        response = await client.create(
            messages=[UserMessage(content="فقط بنویس: اتصال برقرار است", source="user")]
        )
        print("پاسخ مدل:", response.content)
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
