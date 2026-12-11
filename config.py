import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str


def get_settings() -> Settings:
    api_key = os.getenv("AVALAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "AVALAI_API_KEY تنظیم نشده است. آن را در فایل .env قرار دهید."
        )

    return Settings(
        api_key=api_key,
        base_url=os.getenv("AVALAI_BASE_URL", "https://api.avalai.ir/v1"),
        model=os.getenv("AVALAI_MODEL", "gpt-4o-mini"),
    )
