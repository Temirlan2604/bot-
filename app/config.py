import os
from dotenv import load_dotenv

load_dotenv()


def _parse_admin_ids(raw_value: str) -> list[int]:
    if not raw_value.strip():
        return []
    result = []
    for item in raw_value.split(","):
        item = item.strip()
        if item.isdigit():
            result.append(int(item))
    return result


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///canteen.db").strip()
TIMEZONE = os.getenv("TIMEZONE", "Asia/Oral").strip()
ADMIN_IDS = _parse_admin_ids(os.getenv("ADMIN_IDS", ""))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env")