import asyncio

from agents import ask, build_agents, make_model_client
from config import get_settings


async def main():
    settings = get_settings()
    model_client = make_model_client(settings)
    author, editor, storyteller = build_agents(model_client)

    try:
        print("=== تست نویسنده ===")
        print(await ask(author, "در یک جمله بگو وظیفه‌ات چیست."))

        print("\n=== تست ویراستار ===")
        print(await ask(editor, "در یک جمله بگو وظیفه‌ات چیست."))

        print("\n=== تست داستان‌گو ===")
        print(await ask(storyteller, "در یک جمله بگو وظیفه‌ات چیست."))
    finally:
        await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())
