from enum import IntEnum


class ProductStates(IntEnum):
    NAME = 1
    DESCRIPTION = 2
    PRICE = 3
    CONFIRM = 4


class ClassStates(IntEnum):
    NAME = 10
    SHIFT = 11


class AssignStates(IntEnum):
    TELEGRAM_ID = 20
    CLASS_NAME = 21


class RemoveStates(IntEnum):
    TELEGRAM_ID = 30
    CLASS_NAME = 31