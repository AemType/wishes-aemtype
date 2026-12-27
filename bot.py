import asyncio
import os

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from database import (
    create_tables,
    add_wish,
    get_wishes,
    get_wish,
    delete_wish
)
from keyboards import get_main_keyboard


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

if not BOT_TOKEN:
    raise ValueError("Не найден BOT_TOKEN в файле .env")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


class WishForm(StatesGroup):
    title = State()
    price = State()
    link = State()
    photo = State()
    category = State()


class DeleteForm(StatesGroup):
    choosing = State()
    confirming = State()


def get_delete_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Да, удалить")],
            [KeyboardButton(text="Отмена")]
        ],
        resize_keyboard=True
    )


def get_category_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="♡ Техника"),
                KeyboardButton(text="✧ Одежда")
            ],
            [
                KeyboardButton(text="☾ Косметика"),
                KeyboardButton(text="♧ Другое")
            ]
        ],
        resize_keyboard=True
    )


@dp.message(CommandStart())
async def start(message: Message):
    is_owner = message.from_user.id == OWNER_ID

    if is_owner:
        text = (
            "♡ Добро пожаловать в Wishes AemType!\n\n"
            "Здесь ты можешь сохранять свои желания "
            "и управлять своим вишлистом. 💜"
        )
    else:
        text = (
            "♡ Добро пожаловать в Wishes AemType!\n\n"
            "Здесь можно посмотреть список желаний."
        )

    await message.answer(
        text,
        reply_markup=get_main_keyboard(is_owner)
    )


@dp.message(lambda message: message.text == "✧ Добавить желание")
async def add_wish_start(message: Message, state: FSMContext):
    if message.from_user.id != OWNER_ID:
        return

    await state.clear()
    await state.set_state(WishForm.title)
    await message.answer("♡ Напиши название желания.")


@dp.message(WishForm.title)
async def process_title(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("♡ Напиши название текстом.")
        return

    await state.update_data(title=message.text.strip())
    await state.set_state(WishForm.price)
    await message.answer(
        "♡ Укажи примерную цену в рублях. Если цены нет, напиши 0."
    )


@dp.message(WishForm.price)
async def process_price(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("♡ Введи цену числом.")
        return

    try:
        price = float(message.text.replace(",", "."))
        if price < 0:
            raise ValueError
    except ValueError:
        await message.answer("♡ Введи корректную цену, например 1500 или 0.")
        return

    await state.update_data(price=price)
    await state.set_state(WishForm.link)
    await message.answer(
        "♡ Отправь ссылку на товар. Если ссылки нет, напиши: нет"
    )


@dp.message(WishForm.link)
async def process_link(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("♡ Отправь ссылку текстом.")
        return

    link = message.text.strip()

    if link.lower() == "нет":
        link = None
    elif not link.startswith(("https://", "http://")):
        await message.answer(
            "♡ Ссылка должна начинаться с https:// или http://"
        )
        return

    await state.update_data(link=link)
    await state.set_state(WishForm.photo)
    await message.answer("♡ Теперь отправь фотографию товара.")


@dp.message(WishForm.photo)
async def process_photo(message: Message, state: FSMContext):
    if not message.photo:
        await message.answer(
            "♡ Пожалуйста, отправь именно фотографию товара."
        )
        return

    photo_id = message.photo[-1].file_id

    await state.update_data(photo=photo_id)
    await state.set_state(WishForm.category)

    await message.answer(
        "♡ Выбери категорию желания:",
        reply_markup=get_category_keyboard()
    )


@dp.message(WishForm.category)
async def process_category(message: Message, state: FSMContext):
    categories = [
        "♡ Техника",
        "✧ Одежда",
        "☾ Косметика",
        "♧ Другое"
    ]

    if message.text not in categories:
        await message.answer(
            "♡ Пожалуйста, выбери категорию кнопкой.",
            reply_markup=get_category_keyboard()
        )
        return

    data = await state.get_data()

    add_wish(
        owner_id=message.from_user.id,
        title=data["title"],
        description=None,
        price=data["price"],
        photo=data["photo"],
        link=data["link"],
        category=message.text
    )

    await state.clear()

    await message.answer(
        "✧ Желание успешно сохранено! 💜",
        reply_markup=get_main_keyboard(True)
    )


@dp.message(lambda message: message.text == "♡ Мои желания")
async def show_my_wishes(message: Message):
    if message.from_user.id != OWNER_ID:
        return

    wishes = get_wishes(OWNER_ID)

    if not wishes:
        await message.answer("♡ Пока желаний нет.")
        return

    text = "♡ Твой список желаний:\n\n"

    for wish in wishes:
        wish_id, title, price = wish
        text += f"#{wish_id} — {title} — {price:g} ₽\n"

    await message.answer(text)


@dp.message(lambda message: message.text == "♡ Посмотреть желания")
async def show_public_wishes(message: Message):
    wishes = get_wishes(OWNER_ID)

    if not wishes:
        await message.answer("♡ Пока желаний нет.")
        return

    text = "♡ Список желаний:\n\n"

    for wish in wishes:
        wish_id, title, price = wish
        text += f"♡ {title} — {price:g} ₽\n"

    await message.answer(text)


@dp.message(lambda message: message.text == "✕ Удалить желание")
async def delete_wish_start(message: Message, state: FSMContext):
    if message.from_user.id != OWNER_ID:
        return

    wishes = get_wishes(OWNER_ID)

    if not wishes:
        await message.answer("♡ Пока нечего удалять.")
        return

    text = "♡ Напиши номер желания, которое нужно удалить:\n\n"

    for wish in wishes:
        wish_id, title, price = wish
        text += f"#{wish_id} — {title} — {price:g} ₽\n"

    await state.clear()
    await state.set_state(DeleteForm.choosing)
    await message.answer(text)


@dp.message(DeleteForm.choosing)
async def choose_wish_to_delete(message: Message, state: FSMContext):
    if message.from_user.id != OWNER_ID:
        return

    if not message.text or not message.text.isdigit():
        await message.answer("♡ Отправь номер желания цифрами.")
        return

    wish_id = int(message.text)
    wish = get_wish(wish_id, OWNER_ID)

    if wish is None:
        await message.answer("♡ Желание с таким номером не найдено.")
        return

    await state.update_data(delete_id=wish_id)
    await state.set_state(DeleteForm.confirming)

    await message.answer(
        f"♡ Ты точно хочешь удалить «{wish[1]}»?",
        reply_markup=get_delete_keyboard()
    )


@dp.message(DeleteForm.confirming)
async def confirm_delete(message: Message, state: FSMContext):
    if message.from_user.id != OWNER_ID:
        return

    if message.text == "Отмена":
        await state.clear()
        await message.answer(
            "♡ Удаление отменено.",
            reply_markup=get_main_keyboard(True)
        )
        return

    if message.text != "Да, удалить":
        await message.answer(
            "♡ Выбери «Да, удалить» или «Отмена»."
        )
        return

    data = await state.get_data()
    wish_id = data.get("delete_id")

    if delete_wish(wish_id, OWNER_ID):
        text = "✧ Желание успешно удалено! 💜"
    else:
        text = "♡ Не удалось найти это желание."

    await state.clear()
    await message.answer(
        text,
        reply_markup=get_main_keyboard(True)
    )


@dp.message(Command("myid"))
async def show_my_id(message: Message):
    await message.answer(
        f"Твой Telegram ID: {message.from_user.id}"
    )


async def main():
    create_tables()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())