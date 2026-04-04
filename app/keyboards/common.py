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

    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def admin_products_menu() -> ReplyKeyboardMarkup:
    keyboard = [
        ["Добавить товар", "Список товаров"],
        ["Назад в меню"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def admin_classes_menu() -> ReplyKeyboardMarkup:
    keyboard = [
        ["Добавить класс", "Список классов"],
        ["Назначить старосту", "Снять старосту"],
        ["Назад в меню"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def admin_users_menu() -> ReplyKeyboardMarkup:
    keyboard = [
        ["Список пользователей"],
        ["Сделать работником столовой", "Убрать работника столовой"],
        ["Назад в меню"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def action_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["Отмена", "Главное меню"],
        ],
        resize_keyboard=True
    )