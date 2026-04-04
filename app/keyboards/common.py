from telegram import ReplyKeyboardMarkup


def main_menu_by_role(role: str) -> ReplyKeyboardMarkup:
    if role == "admin":
        keyboard = [
            ["Товары", "Классы"],
            ["Пользователи", "Настройки"],
            ["Отзывы", "Скачать Excel"],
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
        ["Изменить цену", "Скрыть товар"],
        ["Показать товар", "Удалить товар"],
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


def admin_settings_menu() -> ReplyKeyboardMarkup:
    keyboard = [
        ["Открыть неделю заказов", "Закрыть неделю заказов"],
        ["Статус недели", "Тест автозакрытия"],
        ["Назад в меню"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def action_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [["Отмена", "Главное меню"]],
        resize_keyboard=True
    )


def days_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["Понедельник", "Вторник"],
            ["Среда", "Четверг"],
            ["Пятница"],
            ["Отмена", "Главное меню"],
        ],
        resize_keyboard=True
    )


def yes_no_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["Да", "Нет"],
            ["Отмена", "Главное меню"],
        ],
        resize_keyboard=True
    )


def edit_order_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["Удалить позицию", "Очистить заказ"],
            ["Главное меню"],
        ],
        resize_keyboard=True
    )


def rating_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["1", "2", "3", "4", "5"],
            ["Отмена", "Главное меню"],
        ],
        resize_keyboard=True
    )