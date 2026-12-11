import argparse
import asyncio
import json
from pathlib import Path

from config import get_settings
from workflow import generate_story


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="مسیر فایل input.json")
    parser.add_argument("--output", required=True, help="مسیر فایل output.json")
    return parser.parse_args()


async def run(args):
    input_path = Path(args.input)
    output_path = Path(args.output)

    input_data = json.loads(input_path.read_text(encoding="utf-8-sig"))
    settings = get_settings()

    result = await generate_story(input_data, settings)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    story_id = input_data.get("story_id", "story")
    (log_dir / f"{story_id}_log.json").write_text(
        json.dumps(result["log"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"خروجی نوشته شد: {output_path}")
    print(f"لاگ تعامل نوشته شد: {log_dir / f'{story_id}_log.json'}")


def main():
    args = parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
