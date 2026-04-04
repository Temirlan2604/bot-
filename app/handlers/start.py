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
    get_active_products,
    get_product_by_id,
    update_product_price,
    set_product_active,
    delete_product,
    add_class,
    get_all_classes,
    assign_starosta_to_class,
    remove_starosta_from_class,
    remove_kitchen_role,
    get_all_users,
    get_starosta_class_by_user_telegram_id,
    open_new_order_week,
    close_current_order_week,
    get_current_week_status,
    get_or_create_order_for_starosta,
    add_order_item,
    get_order_summary_by_telegram_id,
    get_order_items_for_delete_by_telegram_id,
    delete_order_item_by_item_id_and_telegram_id,
    clear_order_by_telegram_id,
    add_review_by_telegram_id,
    get_all_reviews_text,
    export_orders_to_excel,
)
from app.keyboards.common import (
    main_menu_by_role,
    admin_products_menu,
    admin_classes_menu,
    admin_users_menu,
    admin_settings_menu,
    action_keyboard,
    days_keyboard,
    yes_no_keyboard,
    edit_order_keyboard,
    rating_keyboard,
)
from app.states import (
    ProductStates,
    ClassStates,
    AssignStates,
    RemoveStates,
    OrderStates,
    ReviewStates,
    ConfirmStates,
)


DAY_MAP = {
    "Понедельник": "Понедельник",
    "Вторник": "Вторник",
    "Среда": "Среда",
    "Четверг": "Четверг",
    "Пятница": "Пятница",
}


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not update.message:
        return

    upsert_user(user.id, user.full_name, user.username)

    role = get_user_role(user.id)
    if user.id in ADMIN_IDS and role == "guest":
        set_user_role(user.id, "admin")
        role = "admin"

    text = f"Привет, {user.full_name}!\nТвоя роль: {role}\n\nБот запущен."

    starosta_class = get_starosta_class_by_user_telegram_id(user.id)
    if role == "starosta" and starosta_class:
        text += f"\nТвой класс: {starosta_class[1]} (смена {starosta_class[2]})"

    await update.message.reply_text(text, reply_markup=main_menu_by_role(role))


async def my_id_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user and update.message:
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
        await update.message.reply_text(text, reply_markup=main_menu_by_role(role))
        return

    if update.message.text == "Товары" and role == "admin":
        await update.message.reply_text("Раздел товаров.", reply_markup=admin_products_menu())
        return

    if update.message.text == "Классы" and role == "admin":
        await update.message.reply_text("Раздел классов.", reply_markup=admin_classes_menu())
        return

    if update.message.text == "Пользователи" and role == "admin":
        await update.message.reply_text("Раздел пользователей.", reply_markup=admin_users_menu())
        return

    if update.message.text == "Настройки" and role == "admin":
        await update.message.reply_text("Раздел настроек.", reply_markup=admin_settings_menu())
        return

    if update.message.text == "Статус недели" and role == "admin":
        await update.message.reply_text(get_current_week_status())
        return

    if update.message.text == "Открыть неделю заказов" and role == "admin":
        _, message = open_new_order_week()
        await update.message.reply_text(message)
        return

    if update.message.text == "Закрыть неделю заказов" and role == "admin":
        _, message = close_current_order_week()
        await update.message.reply_text(message)
        return

    if update.message.text == "Тест автозакрытия" and role == "admin":
        _, message = close_current_order_week()
        await update.message.reply_text(f"Результат теста: {message}")
        return

    if update.message.text == "Список товаров":
        products = get_all_products()
        if not products:
            await update.message.reply_text("Пока товаров нет.")
            return

        lines = ["Список товаров:\n"]
        for product_id, name, description, price, is_active in products:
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
        for _, class_name, shift, starosta_name, starosta_tg in classes:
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
        for _, telegram_id, full_name, username, user_role, is_active in users:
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

    if update.message.text == "Мой заказ":
        await update.message.reply_text(get_order_summary_by_telegram_id(user.id))
        return

    if update.message.text == "Отзывы":
        await update.message.reply_text(get_all_reviews_text())
        return

    if update.message.text == "Скачать Excel" and role in {"admin", "kitchen"}:
        file_path = export_orders_to_excel()
        if not file_path:
            await update.message.reply_text("Не удалось сформировать Excel.")
            return
        with open(file_path, "rb") as file:
            await update.message.reply_document(document=file, filename="orders_export.xlsx")
        return

    if update.message.text == "Назад в меню":
        await update.message.reply_text(text, reply_markup=main_menu_by_role(role))
        return

    await update.message.reply_text(text, reply_markup=main_menu_by_role(role))


async def add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if get_user_role(update.effective_user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END
    await update.message.reply_text("Введите название товара:", reply_markup=action_keyboard())
    return ProductStates.NAME


async def add_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["product_name"] = update.message.text.strip()
    await update.message.reply_text("Введите описание товара:", reply_markup=action_keyboard())
    return ProductStates.DESCRIPTION


async def add_product_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["product_description"] = update.message.text.strip()
    await update.message.reply_text("Введите цену товара в тенге, только числом:", reply_markup=action_keyboard())
    return ProductStates.PRICE


async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_price = update.message.text.strip()
    if not raw_price.isdigit():
        await update.message.reply_text(
            "Цена должна быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ProductStates.PRICE

    add_product(
        name=context.user_data.get("product_name", ""),
        description=context.user_data.get("product_description", ""),
        price=int(raw_price),
    )
    name = context.user_data.get("product_name", "")
    context.user_data.clear()

    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(
        f"Товар «{name}» добавлен.",
        reply_markup=main_menu_by_role(role),
    )
    return ConversationHandler.END


async def change_price_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Введи ID товара, у которого нужно изменить цену:",
        reply_markup=action_keyboard(),
    )
    return ProductStates.PRODUCT_ID


async def change_price_product_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_id = update.message.text.strip()
    if not raw_id.isdigit():
        await update.message.reply_text(
            "ID товара должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ProductStates.PRODUCT_ID

    context.user_data["product_id"] = int(raw_id)
    await update.message.reply_text("Введи новую цену:", reply_markup=action_keyboard())
    return ProductStates.NEW_PRICE


async def change_price_new_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_price = update.message.text.strip()
    if not raw_price.isdigit():
        await update.message.reply_text(
            "Цена должна быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ProductStates.NEW_PRICE

    _, message = update_product_price(context.user_data["product_id"], int(raw_price))
    context.user_data.clear()
    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def hide_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Введи ID товара, который нужно скрыть:",
        reply_markup=action_keyboard(),
    )
    return ProductStates.PRODUCT_ID


async def hide_product_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_id = update.message.text.strip()
    if not raw_id.isdigit():
        await update.message.reply_text(
            "ID товара должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ProductStates.PRODUCT_ID

    _, message = set_product_active(int(raw_id), 0)
    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def show_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Введи ID товара, который нужно показать:",
        reply_markup=action_keyboard(),
    )
    return ProductStates.PRODUCT_ID


async def show_product_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_id = update.message.text.strip()
    if not raw_id.isdigit():
        await update.message.reply_text(
            "ID товара должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ProductStates.PRODUCT_ID

    _, message = set_product_active(int(raw_id), 1)
    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def delete_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Введи ID товара, который нужно удалить:",
        reply_markup=action_keyboard(),
    )
    return ConfirmStates.PRODUCT_DELETE_ID


async def delete_product_get_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_id = update.message.text.strip()
    if not raw_id.isdigit():
        await update.message.reply_text(
            "ID товара должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ConfirmStates.PRODUCT_DELETE_ID

    context.user_data["delete_product_id"] = int(raw_id)
    await update.message.reply_text(
        "Ты точно хочешь удалить этот товар?\nНажми Да или Нет.",
        reply_markup=yes_no_keyboard(),
    )
    return ConfirmStates.PRODUCT_DELETE_CONFIRM


async def delete_product_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    answer = update.message.text.strip()

    if answer == "Нет":
        context.user_data.clear()
        role = get_user_role(update.effective_user.id)
        await update.message.reply_text(
            "Удаление отменено.",
            reply_markup=main_menu_by_role(role),
        )
        return ConversationHandler.END

    if answer != "Да":
        await update.message.reply_text("Нажми Да или Нет.", reply_markup=yes_no_keyboard())
        return ConfirmStates.PRODUCT_DELETE_CONFIRM

    product_id = context.user_data.get("delete_product_id")
    _, message = delete_product(product_id)
    context.user_data.clear()

    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def add_class_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if get_user_role(update.effective_user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END
    await update.message.reply_text(
        "Введите название класса, например 5А:",
        reply_markup=action_keyboard(),
    )
    return ClassStates.NAME


async def add_class_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["class_name"] = update.message.text.strip().upper()
    await update.message.reply_text("Введите смену класса: 1 или 2", reply_markup=action_keyboard())
    return ClassStates.SHIFT


async def add_class_shift(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    shift_raw = update.message.text.strip()
    if shift_raw not in {"1", "2"}:
        await update.message.reply_text(
            "Смена должна быть 1 или 2. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return ClassStates.SHIFT

    created = add_class(context.user_data.get("class_name", ""), int(shift_raw))
    class_name = context.user_data.get("class_name", "")
    context.user_data.clear()

    role = get_user_role(update.effective_user.id)
    if not created:
        await update.message.reply_text(
            f"Класс {class_name} уже существует.",
            reply_markup=main_menu_by_role(role),
        )
        return ConversationHandler.END

    await update.message.reply_text(
        f"Класс {class_name} добавлен. Смена: {shift_raw}.",
        reply_markup=main_menu_by_role(role),
    )
    return ConversationHandler.END


async def assign_starosta_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if get_user_role(update.effective_user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END
    await update.message.reply_text(
        "Введи Telegram ID пользователя, которого нужно назначить старостой.\n"
        "Важно: этот пользователь должен сначала нажать /start.",
        reply_markup=action_keyboard(),
    )
    return AssignStates.TELEGRAM_ID


async def assign_starosta_telegram_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    tg_id_raw = update.message.text.strip()
    if not tg_id_raw.isdigit():
        await update.message.reply_text(
            "Telegram ID должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return AssignStates.TELEGRAM_ID
    context.user_data["assign_starosta_tg_id"] = int(tg_id_raw)
    await update.message.reply_text(
        "Теперь введи название класса, например 5А:",
        reply_markup=action_keyboard(),
    )
    return AssignStates.CLASS_NAME


async def assign_starosta_class_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _, message = assign_starosta_to_class(
        context.user_data.get("assign_starosta_tg_id"),
        update.message.text.strip().upper(),
    )
    context.user_data.clear()
    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def remove_starosta_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if get_user_role(update.effective_user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END
    await update.message.reply_text(
        "Введи название класса, с которого нужно снять старосту. Например: 5А",
        reply_markup=action_keyboard(),
    )
    return RemoveStates.CLASS_NAME


async def remove_starosta_class(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _, message = remove_starosta_from_class(update.message.text.strip().upper())
    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def set_kitchen_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if get_user_role(update.effective_user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END
    await update.message.reply_text(
        "Введи Telegram ID пользователя, которого нужно сделать работником столовой.\n"
        "Важно: пользователь должен сначала нажать /start.",
        reply_markup=action_keyboard(),
    )
    return AssignStates.TELEGRAM_ID


async def set_kitchen_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    tg_id_raw = update.message.text.strip()
    if not tg_id_raw.isdigit():
        await update.message.reply_text(
            "Telegram ID должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return AssignStates.TELEGRAM_ID

    updated = set_user_role(int(tg_id_raw), "kitchen")
    role = get_user_role(update.effective_user.id)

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
    if get_user_role(update.effective_user.id) != "admin":
        await update.message.reply_text("У тебя нет доступа к этой функции.")
        return ConversationHandler.END
    await update.message.reply_text(
        "Введи Telegram ID пользователя, у которого нужно убрать роль работника столовой.",
        reply_markup=action_keyboard(),
    )
    return RemoveStates.TELEGRAM_ID


async def remove_kitchen_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    tg_id_raw = update.message.text.strip()
    if not tg_id_raw.isdigit():
        await update.message.reply_text(
            "Telegram ID должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return RemoveStates.TELEGRAM_ID

    _, message = remove_kitchen_role(int(tg_id_raw))
    role = get_user_role(update.effective_user.id)
    await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
    return ConversationHandler.END


async def start_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    role = get_user_role(update.effective_user.id)
    if role != "starosta":
        await update.message.reply_text("Только староста может оформлять заказ.")
        return ConversationHandler.END

    order_id, message = get_or_create_order_for_starosta(update.effective_user.id)
    if not order_id:
        await update.message.reply_text(message, reply_markup=main_menu_by_role(role))
        return ConversationHandler.END

    context.user_data["order_id"] = order_id
    await update.message.reply_text("Выбери день недели:", reply_markup=days_keyboard())
    return OrderStates.DAY


async def order_day(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    day_text = update.message.text.strip()
    if day_text not in DAY_MAP:
        await update.message.reply_text("Выбери день из кнопок ниже.", reply_markup=days_keyboard())
        return OrderStates.DAY

    context.user_data["order_day"] = DAY_MAP[day_text]
    products = get_active_products()

    if not products:
        await update.message.reply_text(
            "Сейчас нет активных товаров.",
            reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
        )
        return ConversationHandler.END

    lines = ["Введите ID товара из списка:\n"]
    for product_id, name, description, price in products:
        lines.append(f"{product_id}. {name} — {price} тг\nОписание: {description or '-'}\n")

    await update.message.reply_text("\n".join(lines), reply_markup=action_keyboard())
    return OrderStates.PRODUCT


async def order_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_product_id = update.message.text.strip()
    if not raw_product_id.isdigit():
        await update.message.reply_text(
            "ID товара должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return OrderStates.PRODUCT

    product = get_product_by_id(int(raw_product_id))
    if not product or not product[4]:
        await update.message.reply_text(
            "Товар не найден или недоступен. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return OrderStates.PRODUCT

    context.user_data["product_id"] = int(raw_product_id)
    await update.message.reply_text(
        f"Введите количество для товара «{product[1]}»:",
        reply_markup=action_keyboard(),
    )
    return OrderStates.QUANTITY


async def order_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_quantity = update.message.text.strip()
    if not raw_quantity.isdigit():
        await update.message.reply_text(
            "Количество должно быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return OrderStates.QUANTITY

    quantity = int(raw_quantity)
    if quantity <= 0:
        await update.message.reply_text(
            "Количество должно быть больше 0.",
            reply_markup=action_keyboard(),
        )
        return OrderStates.QUANTITY

    success, message = add_order_item(
        order_id=context.user_data.get("order_id"),
        day_of_week=context.user_data.get("order_day"),
        product_id=context.user_data.get("product_id"),
        quantity=quantity,
    )

    if not success:
        await update.message.reply_text(
            message,
            reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
        )
        return ConversationHandler.END

    await update.message.reply_text(
        f"{message}\nДобавить еще позицию?",
        reply_markup=yes_no_keyboard(),
    )
    return OrderStates.ADD_MORE


async def order_add_more(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    answer = update.message.text.strip()
    if answer == "Да":
        await update.message.reply_text("Выбери день недели:", reply_markup=days_keyboard())
        return OrderStates.DAY

    if answer == "Нет":
        summary = get_order_summary_by_telegram_id(update.effective_user.id)
        await update.message.reply_text(
            summary,
            reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
        )
        context.user_data.clear()
        return ConversationHandler.END

    await update.message.reply_text("Нажми «Да» или «Нет».", reply_markup=yes_no_keyboard())
    return OrderStates.ADD_MORE


async def edit_order_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        get_order_summary_by_telegram_id(update.effective_user.id),
        reply_markup=edit_order_keyboard(),
    )


async def delete_item_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        get_order_items_for_delete_by_telegram_id(update.effective_user.id),
        reply_markup=action_keyboard(),
    )
    return OrderStates.DELETE_ITEM_ID


async def delete_item_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_item_id = update.message.text.strip()
    if not raw_item_id.isdigit():
        await update.message.reply_text(
            "ID позиции должен быть числом. Попробуй еще раз:",
            reply_markup=action_keyboard(),
        )
        return OrderStates.DELETE_ITEM_ID

    _, message = delete_order_item_by_item_id_and_telegram_id(
        int(raw_item_id),
        update.effective_user.id,
    )
    await update.message.reply_text(
        f"{message}\n\n{get_order_summary_by_telegram_id(update.effective_user.id)}",
        reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
    )
    return ConversationHandler.END


async def clear_order_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Ты точно хочешь очистить весь заказ?\nНажми Да или Нет.",
        reply_markup=yes_no_keyboard(),
    )
    return OrderStates.CLEAR_CONFIRM


async def clear_order_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    answer = update.message.text.strip()

    if answer == "Нет":
        await update.message.reply_text(
            "Очистка отменена.",
            reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
        )
        return ConversationHandler.END

    if answer != "Да":
        await update.message.reply_text("Нажми Да или Нет.", reply_markup=yes_no_keyboard())
        return OrderStates.CLEAR_CONFIRM

    _, message = clear_order_by_telegram_id(update.effective_user.id)
    await update.message.reply_text(
        message,
        reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
    )
    return ConversationHandler.END


async def review_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    role = get_user_role(update.effective_user.id)
    if role != "starosta":
        await update.message.reply_text("Только староста может оставлять отзыв.")
        return ConversationHandler.END

    await update.message.reply_text("Поставь оценку от 1 до 5:", reply_markup=rating_keyboard())
    return ReviewStates.RATING


async def review_rating(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw_rating = update.message.text.strip()
    if raw_rating not in {"1", "2", "3", "4", "5"}:
        await update.message.reply_text("Выбери оценку от 1 до 5.", reply_markup=rating_keyboard())
        return ReviewStates.RATING

    context.user_data["review_rating"] = int(raw_rating)
    await update.message.reply_text("Напиши комментарий к кухне:", reply_markup=action_keyboard())
    return ReviewStates.COMMENT


async def review_comment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    rating = context.user_data.get("review_rating")
    comment = update.message.text.strip()

    _, message = add_review_by_telegram_id(update.effective_user.id, rating, comment)
    context.user_data.clear()

    await update.message.reply_text(
        message,
        reply_markup=main_menu_by_role(get_user_role(update.effective_user.id)),
    )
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

    change_price_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Изменить цену$"), change_price_start)],
        states={
            ProductStates.PRODUCT_ID: [MessageHandler(text_without_cancel, change_price_product_id)],
            ProductStates.NEW_PRICE: [MessageHandler(text_without_cancel, change_price_new_price)],
        },
        fallbacks=common_fallbacks,
    )

    hide_product_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Скрыть товар$"), hide_product_start)],
        states={
            ProductStates.PRODUCT_ID: [MessageHandler(text_without_cancel, hide_product_by_id)],
        },
        fallbacks=common_fallbacks,
    )

    show_product_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Показать товар$"), show_product_start)],
        states={
            ProductStates.PRODUCT_ID: [MessageHandler(text_without_cancel, show_product_by_id)],
        },
        fallbacks=common_fallbacks,
    )

    delete_product_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Удалить товар$"), delete_product_start)],
        states={
            ConfirmStates.PRODUCT_DELETE_ID: [MessageHandler(text_without_cancel, delete_product_get_id)],
            ConfirmStates.PRODUCT_DELETE_CONFIRM: [MessageHandler(text_without_cancel, delete_product_confirm)],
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

    order_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Сделать заказ$"), start_order)],
        states={
            OrderStates.DAY: [MessageHandler(text_without_cancel, order_day)],
            OrderStates.PRODUCT: [MessageHandler(text_without_cancel, order_product)],
            OrderStates.QUANTITY: [MessageHandler(text_without_cancel, order_quantity)],
            OrderStates.ADD_MORE: [MessageHandler(text_without_cancel, order_add_more)],
        },
        fallbacks=common_fallbacks,
    )

    delete_item_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Удалить позицию$"), delete_item_start)],
        states={
            OrderStates.DELETE_ITEM_ID: [MessageHandler(text_without_cancel, delete_item_by_id)],
        },
        fallbacks=common_fallbacks,
    )

    clear_order_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Очистить заказ$"), clear_order_handler)],
        states={
            OrderStates.CLEAR_CONFIRM: [MessageHandler(text_without_cancel, clear_order_confirm)],
        },
        fallbacks=common_fallbacks,
    )

    review_conversation = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Оставить отзыв$"), review_start)],
        states={
            ReviewStates.RATING: [MessageHandler(text_without_cancel, review_rating)],
            ReviewStates.COMMENT: [MessageHandler(text_without_cancel, review_comment)],
        },
        fallbacks=common_fallbacks,
    )

    return [
        CommandHandler("start", start_command),
        CommandHandler("myid", my_id_command),
        add_product_conversation,
        change_price_conversation,
        hide_product_conversation,
        show_product_conversation,
        delete_product_conversation,
        add_class_conversation,
        assign_starosta_conversation,
        remove_starosta_conversation,
        set_kitchen_conversation,
        remove_kitchen_conversation,
        order_conversation,
        delete_item_conversation,
        clear_order_conversation,
        review_conversation,
        MessageHandler(filters.Regex("^Изменить заказ$"), edit_order_start),
        MessageHandler(filters.TEXT & ~filters.COMMAND, main_menu_handler),
    ]