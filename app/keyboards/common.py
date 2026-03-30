from telegram import ReplyKeyboardMarkup


def main_menu_by_role(role: str) -> ReplyKeyboardMarkup:
    if role == "admin":
        keyboard = [
            ["Товары", "Классы"],
            ["Пользователи", "Настройки"],
            ["Мой заказ", "Отзывы"],
        ]
    elif role == "starosta":
        keyboard = [
            ["Сделать заказ", "Мой заказ"],
            ["Изменить заказ", "Оставить отзыв"],
        ]
    elif role == "kitchen":
        keyboard = [
            ["Сводка заказов", "Скачать Excel"],
            ["Отзывы"],
        ]
    else:
        keyboard = [
            ["Главное меню"],
        ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def admin_products_menu() -> ReplyKeyboardMarkup:
    keyboard = [
        ["Добавить товар", "Список товаров"],
        ["Назад в меню"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([["Отмена"]], resize_keyboard=True)