import logging
from datetime import time

from telegram.ext import ApplicationBuilder, ContextTypes

from app.config import BOT_TOKEN
from app.db.database import init_db, close_current_order_week
from app.handlers.start import get_handlers


logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)


async def auto_close_week(context: ContextTypes.DEFAULT_TYPE) -> None:
    _, message = close_current_order_week()
    logging.info("Автозакрытие недели: %s", message)


def main() -> None:
    init_db()

    application = ApplicationBuilder().token(BOT_TOKEN).build()

    for handler in get_handlers():
        application.add_handler(handler)

    application.job_queue.run_daily(
        auto_close_week,
        time=time(hour=0, minute=0, second=0),
        days=(5,),
        name="auto_close_week",
    )

    print("Бот запущен...")
    application.run_polling()