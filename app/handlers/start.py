from telegram import Update
from telegram.ext import (
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
    ConversationHandler,
)

from app.config import ADMIN_IDS
from app.db.database import (
    upsert_user,
    get_user_role,
    set_user_role,
    add_product,
    get_all_products,
)
from app.keyboards.common import main_menu_by_role, admin_products_menu, back_keyboard
from app.states import ProductStates


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user:
        return

    upsert_user(
        telegram_id=user.id,
        full_name=user.full_name,
        username=user.username,
    )

    role = get_user_role(user.id)

    if user.id in ADMIN_IDS and role == "guest":
        set_user_role(user.id, "admin")
        role = "admin"

    text = (
        f"Привет, {user.full_name}!\n"
        f"Твоя роль: {role}\n\n"
        "Бот запущен."
    )

    await update.message.reply_text(
        text,
        reply_markup=main_menu_by_role(role),
    )


async def main_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user:
        return

    role = get_user_role(user.id)
    text = "Главное меню."

    if update.message.text == "Товары" and role == "admin":
        await update.message.reply_text(
            "Раздел товаров.",
            reply_markup=admin_products_menu(),
        )
        return

    if update.message.text == "Список товаров":
        products = get_all_products()
        if not products:
            await update.message.reply_text("Пока товаров нет.")
            return

        lines = ["Список товаров:\n"]
        for product in products:
            product_id, name, description, price, is_active = product
            status = "активен" if is_active else "скрыт"
            lines.append(
                f"{product_id}. {name} — {price} тг [{status}]\n"
                f"Описание: {description or '-'}\n"
            )

        await update.message.reply_text("\n".join(lines))
        return

    if update.message.text == "Назад в меню":
        await update.message.reply_text(
            text,
            reply_markup=main_menu_by_role(role),
        )
        return

    await update.message.reply_text(
        text,
        reply_markup=main_menu_by_role(role),
    )


async def add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user:
        return ConversationHandler.END

    role = get_user_role(user.id)
    if role != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введите название товара:",
        reply_markup=back_keyboard(),
    )
    return ProductStates.NAME


async def add_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["product_name"] = update.message.text.strip()
    await update.message.reply_text("Введите описание товара:")
    return ProductStates.DESCRIPTION


async def add_product_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["product_description"] = update.message.text.strip()
    await update.message.reply_text("Введите цену товара в тенге, только числом:")
    return ProductStates.PRICE


async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_price = update.message.text.strip()

    if not raw_price.isdigit():
        await update.message.reply_text("Цена должна быть числом. Попробуй еще раз:")
        return ProductStates.PRICE

    price = int(raw_price)
    name = context.user_data.get("product_name", "")
    description = context.user_data.get("product_description", "")

    add_product(name=name, description=description, price=price)

    context.user_data.clear()

    user = update.effective_user
    role = get_user_role(user.id)

    await update.message.reply_text(
        f"Товар «{name}» добавлен.",
        reply_markup=main_menu_by_role(role),
    )
    return ConversationHandler.END


async def cancel_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()

    user = update.effective_user
    role = get_user_role(user.id) if user else "guest"

    await update.message.reply_text(
        "Действие отменено.",
        reply_markup=main_menu_by_role(role),
    )
    return ConversationHandler.END


def get_handlers():
    add_product_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Добавить товар$"), add_product_start)],
        states={
            ProductStates.NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_name)],
            ProductStates.DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_description)],
            ProductStates.PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_price)],
        },
        fallbacks=[MessageHandler(filters.Regex("^Отмена$"), cancel_action)],
    )

    return [
        CommandHandler("start", start_command),
        add_product_conversation,
        MessageHandler(filters.TEXT & ~filters.COMMAND, main_menu_handler),
    ]