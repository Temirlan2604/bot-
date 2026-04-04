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
    add_class,
    get_all_classes,
    assign_starosta_to_class,
    remove_starosta_from_class,
    remove_kitchen_role,
    get_all_users,
    get_starosta_class_by_user_telegram_id,
)
from app.keyboards.common import (
    main_menu_by_role,
    admin_products_menu,
    admin_classes_menu,
    admin_users_menu,
    action_keyboard,
)
from app.states import ProductStates, ClassStates, AssignStates, RemoveStates


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not update.message:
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

    starosta_class = get_starosta_class_by_user_telegram_id(user.id)
    if role == "starosta" and starosta_class:
        text += f"\nТвой класс: {starosta_class[1]} (смена {starosta_class[2]})"

    await update.message.reply_text(
        text,
        reply_markup=main_menu_by_role(role),
    )


async def my_id_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not update.message:
        return

    await update.message.reply_text(f"Твой Telegram ID: {user.id}")


async def go_to_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()

    user = update.effective_user
    role = get_user_role(user.id) if user else "guest"

    if update.message:
        await update.message.reply_text(
            "Возврат в главное меню.",
            reply_markup=main_menu_by_role(role),
        )
    return ConversationHandler.END


async def cancel_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()

    user = update.effective_user
    role = get_user_role(user.id) if user else "guest"

    if update.message:
        await update.message.reply_text(
            "Действие отменено.",
            reply_markup=main_menu_by_role(role),
        )
    return ConversationHandler.END


async def main_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not update.message:
        return

    role = get_user_role(user.id)
    text = "Главное меню."

    if update.message.text == "Главное меню":
        await update.message.reply_text(
            text,
            reply_markup=main_menu_by_role(role),
        )
        return

    if update.message.text == "Товары" and role == "admin":
        await update.message.reply_text(
            "Раздел товаров.",
            reply_markup=admin_products_menu(),
        )
        return

    if update.message.text == "Классы" and role == "admin":
        await update.message.reply_text(
            "Раздел классов.",
            reply_markup=admin_classes_menu(),
        )
        return

    if update.message.text == "Пользователи" and role == "admin":
        await update.message.reply_text(
            "Раздел пользователей.",
            reply_markup=admin_users_menu(),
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

    if update.message.text == "Список классов":
        classes = get_all_classes()
        if not classes:
            await update.message.reply_text("Пока классов нет.")
            return

        lines = ["Список классов:\n"]
        for class_row in classes:
            _, class_name, shift, starosta_name, starosta_tg = class_row
            starosta_text = f"{starosta_name} ({starosta_tg})" if starosta_name else "не назначен"
            lines.append(
                f"Класс: {class_name}\n"
                f"Смена: {shift}\n"
                f"Староста: {starosta_text}\n"
            )

        await update.message.reply_text("\n".join(lines))
        return

    if update.message.text == "Список пользователей":
        users = get_all_users()
        if not users:
            await update.message.reply_text("Пользователей пока нет.")
            return

        lines = ["Список пользователей:\n"]
        for row in users:
            _, telegram_id, full_name, username, user_role, is_active = row
            username_text = f"@{username}" if username else "-"
            active_text = "активен" if is_active else "отключен"
            lines.append(
                f"{full_name}\n"
                f"ID: {telegram_id}\n"
                f"username: {username_text}\n"
                f"роль: {user_role}\n"
                f"статус: {active_text}\n"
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


# -------------------- ТОВАРЫ --------------------

async def add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not update.message:
        return ConversationHandler.END

    if get_user_role(user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введите название товара:",
        reply_markup=action_keyboard(),
    )
    return ProductStates.NAME


async def add_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    context.user_data["product_name"] = update.message.text.strip()
    await update.message.reply_text("Введите описание товара:", reply_markup=action_keyboard())
    return ProductStates.DESCRIPTION


async def add_product_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    context.user_data["product_description"] = update.message.text.strip()
    await update.message.reply_text("Введите цену товара в тенге, только числом:", reply_markup=action_keyboard())
    return ProductStates.PRICE


async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    raw_price = update.message.text.strip()

    if not raw_price.isdigit():
        await update.message.reply_text("Цена должна быть числом. Попробуй еще раз:", reply_markup=action_keyboard())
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


# -------------------- КЛАССЫ --------------------

async def add_class_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not update.message:
        return ConversationHandler.END

    if get_user_role(user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введите название класса, например 5А:",
        reply_markup=action_keyboard(),
    )
    return ClassStates.NAME


async def add_class_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    class_name = update.message.text.strip().upper()
    context.user_data["class_name"] = class_name
    await update.message.reply_text("Введите смену класса: 1 или 2", reply_markup=action_keyboard())
    return ClassStates.SHIFT


async def add_class_shift(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    shift_raw = update.message.text.strip()
    if shift_raw not in {"1", "2"}:
        await update.message.reply_text("Смена должна быть 1 или 2. Попробуй еще раз:", reply_markup=action_keyboard())
        return ClassStates.SHIFT

    class_name = context.user_data.get("class_name", "")
    shift = int(shift_raw)

    created = add_class(class_name, shift)
    context.user_data.clear()

    user = update.effective_user
    role = get_user_role(user.id)

    if not created:
        await update.message.reply_text(
            f"Класс {class_name} уже существует.",
            reply_markup=main_menu_by_role(role),
        )
        return ConversationHandler.END

    await update.message.reply_text(
        f"Класс {class_name} добавлен. Смена: {shift}.",
        reply_markup=main_menu_by_role(role),
    )
    return ConversationHandler.END


# -------------------- НАЗНАЧИТЬ СТАРОСТУ --------------------

async def assign_starosta_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not update.message:
        return ConversationHandler.END

    if get_user_role(user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введи Telegram ID пользователя, которого нужно назначить старостой.\n"
        "Важно: этот пользователь должен сначала нажать /start.",
        reply_markup=action_keyboard(),
    )
    return AssignStates.TELEGRAM_ID


async def assign_starosta_telegram_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    tg_id_raw = update.message.text.strip()
    if not tg_id_raw.isdigit():
        await update.message.reply_text("Telegram ID должен быть числом. Попробуй еще раз:", reply_markup=action_keyboard())
        return AssignStates.TELEGRAM_ID

    context.user_data["assign_starosta_tg_id"] = int(tg_id_raw)
    await update.message.reply_text("Теперь введи название класса, например 5А:", reply_markup=action_keyboard())
    return AssignStates.CLASS_NAME


async def assign_starosta_class_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    class_name = update.message.text.strip().upper()
    tg_id = context.user_data.get("assign_starosta_tg_id")

    success, message = assign_starosta_to_class(
        starosta_telegram_id=tg_id,
        class_name=class_name,
    )

    context.user_data.clear()

    user = update.effective_user
    role = get_user_role(user.id)

    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


# -------------------- СНЯТЬ СТАРОСТУ --------------------

async def remove_starosta_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not update.message:
        return ConversationHandler.END

    if get_user_role(user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введи название класса, с которого нужно снять старосту. Например: 5А",
        reply_markup=action_keyboard(),
    )
    return RemoveStates.CLASS_NAME


async def remove_starosta_class(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    class_name = update.message.text.strip().upper()
    success, message = remove_starosta_from_class(class_name)

    user = update.effective_user
    role = get_user_role(user.id)

    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


# -------------------- РАБОТНИК СТОЛОВОЙ --------------------

async def set_kitchen_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not update.message:
        return ConversationHandler.END

    if get_user_role(user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введи Telegram ID пользователя, которого нужно сделать работником столовой.\n"
        "Важно: пользователь должен сначала нажать /start.",
        reply_markup=action_keyboard(),
    )
    return AssignStates.TELEGRAM_ID


async def set_kitchen_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    tg_id_raw = update.message.text.strip()
    if not tg_id_raw.isdigit():
        await update.message.reply_text("Telegram ID должен быть числом. Попробуй еще раз:", reply_markup=action_keyboard())
        return AssignStates.TELEGRAM_ID

    telegram_id = int(tg_id_raw)
    updated = set_user_role(telegram_id, "kitchen")

    user = update.effective_user
    role = get_user_role(user.id)

    if not updated:
        await update.message.reply_text(
            "Пользователь не найден. Пусть сначала нажмет /start.",
            reply_markup=main_menu_by_role(role),
        )
        return ConversationHandler.END

    await update.message.reply_text(
        "Пользователь назначен работником столовой.",
        reply_markup=main_menu_by_role(role),
    )
    return ConversationHandler.END


async def remove_kitchen_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not update.message:
        return ConversationHandler.END

    if get_user_role(user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END

    await update.message.reply_text(
        "Введи Telegram ID пользователя, у которого нужно убрать роль работника столовой.",
        reply_markup=action_keyboard(),
    )
    return RemoveStates.TELEGRAM_ID


async def remove_kitchen_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END

    tg_id_raw = update.message.text.strip()
    if not tg_id_raw.isdigit():
        await update.message.reply_text("Telegram ID должен быть числом. Попробуй еще раз:", reply_markup=action_keyboard())
        return RemoveStates.TELEGRAM_ID

    telegram_id = int(tg_id_raw)
    success, message = remove_kitchen_role(telegram_id)

    user = update.effective_user
    role = get_user_role(user.id)

    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


def get_handlers():
    text_without_cancel = (
        filters.TEXT
        & ~filters.COMMAND
        & ~filters.Regex("^(Отмена|Главное меню)$")
    )

    common_fallbacks = [
        MessageHandler(filters.Regex("^Отмена$"), cancel_action),
        MessageHandler(filters.Regex("^Главное меню$"), go_to_main_menu),
    ]

    add_product_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Добавить товар$"), add_product_start)],
        states={
            ProductStates.NAME: [MessageHandler(text_without_cancel, add_product_name)],
            ProductStates.DESCRIPTION: [MessageHandler(text_without_cancel, add_product_description)],
            ProductStates.PRICE: [MessageHandler(text_without_cancel, add_product_price)],
        },
        fallbacks=common_fallbacks,
    )

    add_class_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Добавить класс$"), add_class_start)],
        states={
            ClassStates.NAME: [MessageHandler(text_without_cancel, add_class_name)],
            ClassStates.SHIFT: [MessageHandler(text_without_cancel, add_class_shift)],
        },
        fallbacks=common_fallbacks,
    )

    assign_starosta_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Назначить старосту$"), assign_starosta_start)],
        states={
            AssignStates.TELEGRAM_ID: [MessageHandler(text_without_cancel, assign_starosta_telegram_id)],
            AssignStates.CLASS_NAME: [MessageHandler(text_without_cancel, assign_starosta_class_name)],
        },
        fallbacks=common_fallbacks,
    )

    remove_starosta_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Снять старосту$"), remove_starosta_start)],
        states={
            RemoveStates.CLASS_NAME: [MessageHandler(text_without_cancel, remove_starosta_class)],
        },
        fallbacks=common_fallbacks,
    )

    set_kitchen_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Сделать работником столовой$"), set_kitchen_start)],
        states={
            AssignStates.TELEGRAM_ID: [MessageHandler(text_without_cancel, set_kitchen_by_id)],
        },
        fallbacks=common_fallbacks,
    )

    remove_kitchen_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Убрать работника столовой$"), remove_kitchen_start)],
        states={
            RemoveStates.TELEGRAM_ID: [MessageHandler(text_without_cancel, remove_kitchen_by_id)],
        },
        fallbacks=common_fallbacks,
    )

    return [
        CommandHandler("start", start_command),
        CommandHandler("myid", my_id_command),
        add_product_conversation,
        add_class_conversation,
        assign_starosta_conversation,
        remove_starosta_conversation,
        set_kitchen_conversation,
        remove_kitchen_conversation,
        MessageHandler(filters.TEXT & ~filters.COMMAND, main_menu_handler),
    ]