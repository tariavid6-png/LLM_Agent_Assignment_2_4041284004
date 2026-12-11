import asyncio
import json
import re
from typing import Any

from agents import ask, build_agents, make_model_client
from config import Settings

MAX_AUTHOR_REVISIONS = 2
STAGE_DELAY_SECONDS = 3

AUTHOR_USER = """
مشخصات ورودی:
{context}

بر اساس این مشخصات، پیش‌نویس کامل داستان را بنویس.
"""

AUTHOR_REVISION_USER = """
مشخصات ورودی:
{context}

پیش‌نویس قبلی:
{previous_draft}

بازخورد ویراستار:
{feedback}

پیش‌نویس را با رعایت دقیق بازخورد ویراستار بازنویسی کن.
"""

EDITOR_USER = """
مشخصات ورودی:
{context}

پیش‌نویس نویسنده:
{draft}

این پیش‌نویس را ارزیابی کن و فقط JSON خروجی بده.
"""

STORYTELLER_USER = """
مشخصات ورودی:
{context}

نسخه تأییدشده داستان:
{approved_story}

این داستان را برای بلندخوانی کودک بازنویسی کن.
"""

FINAL_EDITOR_USER = """
مشخصات ورودی:
{context}

نسخه تأییدشده نویسنده:
{approved_story}

روایت داستان‌گو:
{narrative}

بررسی کن که داستان‌گو محتوا، شخصیت‌ها، پایان و محدودیت‌های ایمنی را حفظ کرده باشد.
فقط JSON خروجی بده.
"""

STORYTELLER_REVISION_USER = """
مشخصات ورودی:
{context}

نسخه تأییدشده داستان:
{approved_story}

روایت قبلی داستان‌گو:
{narrative}

بازخورد ویراستار نهایی:
{feedback}

روایت را بدون تغییر خط داستانی اصلاح کن.
"""


def _join(value: Any) -> str:
    if isinstance(value, list):
        return "، ".join(str(item) for item in value)
    return str(value)


def format_input(input_data: dict) -> str:
    child = input_data.get("child", {})
    request = child.get("story_request", {})

    return "\n".join(
        [
            f"story_id: {input_data.get('story_id', '')}",
            f"نام کودک: {child.get('first_name', '')}",
            f"سن: {child.get('age', '')}",
            f"علایق: {_join(child.get('interests', []))}",
            f"شخصیت محبوب: {child.get('favorite_character', '')}",
            f"سطح خواندن: {child.get('reading_level', '')}",
            f"موضوع: {request.get('theme', '')}",
            f"پیام اخلاقی: {request.get('moral', '')}",
            f"فضا: {request.get('setting', '')}",
            f"طول تقریبی: {request.get('target_word_count', '')} کلمه",
            f"عناصر الزامی: {_join(request.get('must_include', []))}",
            f"موارد پرهیز: {_join(request.get('avoid', []))}",
        ]
    )


def extract_json(text: str) -> dict | None:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None

    try:
        return json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError:
        return None


def parse_editor_review(text: str) -> dict:
    data = extract_json(text)
    if not data:
        return {
            "approved": False,
            "feedback": text[:3000],
            "missing_requirements": [],
            "safety_issues": ["خروجی ویراستار JSON معتبر نبود."],
        }

    return {
        "approved": bool(data.get("approved", False)),
        "feedback": str(data.get("feedback", "")),
        "missing_requirements": data.get("missing_requirements", []),
        "safety_issues": data.get("safety_issues", []),
    }


async def generate_story(input_data: dict, settings: Settings) -> dict:
    model_client = make_model_client(settings)
    author, editor, storyteller = build_agents(model_client)

    context = format_input(input_data)
    log: list[dict] = []
    editor_reviews: list[dict] = []

    try:
        draft = await ask(author, AUTHOR_USER.format(context=context))
        log.append({"agent": "Author", "stage": "initial", "output": draft})
        await asyncio.sleep(STAGE_DELAY_SECONDS)

        best_draft = draft
        author_approved = False

        for attempt in range(MAX_AUTHOR_REVISIONS + 1):
            review_text = await ask(
                editor,
                EDITOR_USER.format(context=context, draft=draft),
            )
            review = parse_editor_review(review_text)

            editor_reviews.append(
                {
                    "stage": f"author_review_{attempt + 1}",
                    "raw": review_text,
                    "parsed": review,
                }
            )
            log.append(
                {
                    "agent": "Editor",
                    "stage": f"author_review_{attempt + 1}",
                    "output": review_text,
                }
            )

            if review["approved"]:
                author_approved = True
                best_draft = draft
                break

            best_draft = draft

            if attempt == MAX_AUTHOR_REVISIONS:
                break

            await asyncio.sleep(STAGE_DELAY_SECONDS)

            draft = await ask(
                author,
                AUTHOR_REVISION_USER.format(
                    context=context,
                    previous_draft=draft,
                    feedback=review["feedback"],
                ),
            )
            best_draft = draft
            log.append(
                {
                    "agent": "Author",
                    "stage": f"revision_{attempt + 1}",
                    "output": draft,
                }
            )
            await asyncio.sleep(STAGE_DELAY_SECONDS)

        narrative = await ask(
            storyteller,
            STORYTELLER_USER.format(
                context=context,
                approved_story=best_draft,
            ),
        )
        log.append({"agent": "Storyteller", "stage": "initial", "output": narrative})
        await asyncio.sleep(STAGE_DELAY_SECONDS)

        final_review_text = await ask(
            editor,
            FINAL_EDITOR_USER.format(
                context=context,
                approved_story=best_draft,
                narrative=narrative,
            ),
        )
        final_review = parse_editor_review(final_review_text)
        editor_reviews.append(
            {
                "stage": "final_storyteller_review",
                "raw": final_review_text,
                "parsed": final_review,
            }
        )
        log.append(
            {
                "agent": "Editor",
                "stage": "final_storyteller_review",
                "output": final_review_text,
            }
        )

        if not final_review["approved"]:
            await asyncio.sleep(STAGE_DELAY_SECONDS)
            narrative = await ask(
                storyteller,
                STORYTELLER_REVISION_USER.format(
                    context=context,
                    approved_story=best_draft,
                    narrative=narrative,
                    feedback=final_review["feedback"],
                ),
            )
            log.append(
                {
                    "agent": "Storyteller",
                    "stage": "revision_after_final_review",
                    "output": narrative,
                }
            )
            await asyncio.sleep(STAGE_DELAY_SECONDS)

            final_review_text = await ask(
                editor,
                FINAL_EDITOR_USER.format(
                    context=context,
                    approved_story=best_draft,
                    narrative=narrative,
                ),
            )
            final_review = parse_editor_review(final_review_text)
            editor_reviews.append(
                {
                    "stage": "final_storyteller_review_2",
                    "raw": final_review_text,
                    "parsed": final_review,
                }
            )
            log.append(
                {
                    "agent": "Editor",
                    "stage": "final_storyteller_review_2",
                    "output": final_review_text,
                }
            )

        return {
            "story_id": input_data.get("story_id"),
            "final_story": narrative,
            "approved_author_draft": best_draft,
            "storyteller_version": narrative,
            "author_approved": author_approved,
            "editor_reviews": editor_reviews,
            "log": log,
        }

    finally:
        await model_client.close()


