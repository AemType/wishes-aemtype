from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_main_keyboard(is_owner: bool):
    if is_owner:
        buttons = [
            [
                KeyboardButton(text="♡ Мои желания"),
                KeyboardButton(text="✧ Добавить желание")
            ],
            [
                KeyboardButton(text="✕ Удалить желание"),
                KeyboardButton(text="☾ Категории")
            ],
            [
                KeyboardButton(text="✓ Куплено"),
                KeyboardButton(text="♧ Мой бюджет")
            ]
        ]
    else:
        buttons = [
            [
                KeyboardButton(text="♡ Посмотреть желания")
            ],
            [
                KeyboardButton(text="☾ Категории")
            ]
        ]

    return ReplyKeyboardMarkup(
        keyboard=buttons,
        resize_keyboard=True,
        input_field_placeholder="Выбери раздел ✨"
    )