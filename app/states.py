from enum import IntEnum


class ProductStates(IntEnum):
    NAME = 1
    DESCRIPTION = 2
    PRICE = 3
    CONFIRM = 4
    PRODUCT_ID = 5
    NEW_PRICE = 6


class ClassStates(IntEnum):
    NAME = 10
    SHIFT = 11


class AssignStates(IntEnum):
    TELEGRAM_ID = 20
    CLASS_NAME = 21


class RemoveStates(IntEnum):
    TELEGRAM_ID = 30
    CLASS_NAME = 31


class OrderStates(IntEnum):
    DAY = 40
    PRODUCT = 41
    QUANTITY = 42
    ADD_MORE = 43
    DELETE_ITEM_ID = 44
    CLEAR_CONFIRM = 45


class ReviewStates(IntEnum):
    RATING = 50
    COMMENT = 51


class ConfirmStates(IntEnum):
    PRODUCT_DELETE_ID = 60
    PRODUCT_DELETE_CONFIRM = 61