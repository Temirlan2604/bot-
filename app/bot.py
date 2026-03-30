import logging

from telegram.ext import ApplicationBuilder

from app.config import BOT_TOKEN
from app.db.database import init_db
from app.handlers.start import get_handlers


logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)


def main() -> None:
    init_db()

    application = ApplicationBuilder().token(BOT_TOKEN).build()

    for handler in get_handlers():
        application.add_handler(handler)

    print("Бот запущен...")
    application.run_polling()