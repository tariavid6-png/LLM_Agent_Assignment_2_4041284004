# LLM Agent Assignment 2 — سامانه چندعاملی تولید داستان کودک

این پروژه یک سامانه چندعاملی با **Microsoft AutoGen AgentChat** است که با دریافت مشخصات یک کودک و درخواست داستان، یک داستان اختصاصی، منسجم و متناسب با سن تولید می‌کند. سامانه از سه عامل مستقل تشکیل شده است:

- **Author (نویسنده)**: تولید پیش‌نویس اولیه داستان.
- **Editor (ویراستار)**: ارزیابی پیش‌نویس با چک‌لیست و ارائه بازخورد دقیق و قابل اجرا.
- **Storyteller (داستان‌گو)**: تبدیل نسخه تأییدشده به روایتی گرم و مناسب بلندخوانی.

## پیش‌نیازها

- Python 3.10 یا بالاتر (تست‌شده روی 3.12.10)
- یک حساب [AvalAI](https://avalai.ir) و API Key معتبر

## نصب

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

python -m pip install -U pip
python -m pip install -r requirements.txt
تنظیم متغیرهای محیطی
فایل .env.example را به .env کپی کنید و مقادیر را تنظیم کنید:
cp .env.example .env
سپس در .env:
AVALAI_API_KEY=your_api_key_here
AVALAI_BASE_URL=https://api.avalai.ir/v1
AVALAI_MODEL=gpt-4o-mini
اجرا
python main.py --input input.json --output output.json
خروجی در فایل output.json و لاگ کامل تعامل در logs/{story_id}_log.json ذخیره می‌شود.
ساختار پروژه
.
├── main.py             # نقطه ورود CLI
├── config.py           # خواندن تنظیمات از .env
├── prompts.py          # System Message هر سه عامل
├── agents.py           # ساخت Agentها و تابع ask با retry
├── workflow.py         # گردش کار سه‌عاملی و حلقه اصلاح
├── input.json          # ورودی نمونه ۱ (آراد، ۷ ساله)
├── input_02.json       # ورودی نمونه ۲ (نیکا، ۵ ساله)
├── output.json         # خروجی نمونه ۱
├── output_02.json      # خروجی نمونه ۲
├── examples/           # نمونه‌های ورودی/خروجی
├── tests/              # تست‌های اتصال و عامل‌ها
└── logs/               # لاگ تعامل عامل‌ها
گردش کار
ورودی کودک ← Author ← Editor (بازبینی) ← در صورت رد: بازنویسی Author ← Editor ← Storyteller ← Editor (بازبینی نهایی) ← داستان نهایی

حداکثر دو دور بازنویسی برای نویسنده (MAX_AUTHOR_REVISIONS = 2). پس از سقف، بهترین نسخه موجود انتخاب می‌شود.

محدودیت نرخ AvalAI
AvalAI در پلن فعلی ۳ درخواست در هر ۲۴ ثانیه مجاز می‌داند. سامانه با retry نمایی (۱۰ ← ۲۰ ← ۴۰ ← ۸۰ ثانیه) این محدودیت را مدیریت می‌کند.

ایمنی و حریم خصوصی
برای آزمایش فقط از نام‌ها و مشخصات ساختگی استفاده شده است.

سامانه هیچ اطلاعات حساس کودک دریافت یا ذخیره نمی‌کند.

داستان‌ها از نظر خشونت، ترس، مرگ، تهدید و تحقیر بررسی می‌شوند.

