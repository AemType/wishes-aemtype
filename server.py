import os
import math
import json
import base64
from urllib.request import urlopen, Request

from flask import Flask, jsonify, request
from dotenv import load_dotenv
from init_data_py import validate_by_hash, errors

from database import (
    create_tables,
    get_wishes_full,
    get_wish,
    add_wish,
    delete_wish,
    reserve_wish,
    cancel_reservation,
    get_profile,
    save_profile
)


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден")

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

ALLOWED_ORIGIN = "https://aemtype.github.io"

create_tables()
def notify_owner(title, price):
    price_text = (
        f"{price:,.0f} ₽".replace(",", " ")
        if price is not None
        else "Не указана"
    )

    message = (
        "♡ Новое бронирование!\n\n"
        f"🎁 Товар: {title}\n"
        f"💰 Цена: {price_text}\n\n"
        "Твоё желание забронировано!"
    )

    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

        payload = json.dumps({
            "chat_id": OWNER_ID,
            "text": message
        }).encode("utf-8")

        req = Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(req, timeout=5) as response:
            response.read()

    except Exception:
        pass


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin")

    if origin == ALLOWED_ORIGIN:
        response.headers["Access-Control-Allow-Origin"] = ALLOWED_ORIGIN
        response.headers["Access-Control-Allow-Headers"] = (
            "Authorization, Content-Type"
        )
        response.headers["Access-Control-Allow-Methods"] = (
            "GET, POST, DELETE, OPTIONS"
        )
        response.headers["Vary"] = "Origin"

    return response


def get_authorized_user():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("tma "):
        return None

    raw_init_data = authorization[4:]

    try:
        init_data = validate_by_hash(
            raw_init_data,
            BOT_TOKEN,
            expires_in=3600
        )
    except errors.InitDataError:
        return None

    if init_data.user is None:
        return None

    return init_data.user.id


# Получение данных владельца из Telegram
def get_telegram_owner():
    result = {
        "telegram_name": "Владелец",
        "telegram_username": "",
        "telegram_avatar": ""
    }

    try:
        url = (
            f"https://api.telegram.org/bot{BOT_TOKEN}"
            f"/getChat?chat_id={OWNER_ID}"
        )

        with urlopen(url, timeout=5) as response:
            chat_data = json.load(response)

        if not chat_data.get("ok"):
            return result

        chat = chat_data["result"]

        first_name = chat.get("first_name", "")
        last_name = chat.get("last_name", "")

        name = f"{first_name} {last_name}".strip()

        if name:
            result["telegram_name"] = name

        result["telegram_username"] = chat.get("username", "")

        photo = chat.get("photo", {})
        file_id = photo.get("small_file_id")

        if not file_id:
            return result

        file_url = (
            f"https://api.telegram.org/bot{BOT_TOKEN}"
            f"/getFile?file_id={file_id}"
        )

        with urlopen(file_url, timeout=5) as response:
            file_data = json.load(response)

        if not file_data.get("ok"):
            return result

        file_path = file_data["result"].get("file_path")

        if not file_path:
            return result

        download_url = (
            f"https://api.telegram.org/file/bot{BOT_TOKEN}/"
            f"{file_path}"
        )

        with urlopen(download_url, timeout=5) as response:
            image_type = response.headers.get_content_type()
            image_bytes = response.read(500001)

        if image_type not in (
            "image/jpeg",
            "image/png",
            "image/webp"
        ):
            return result

        if len(image_bytes) > 500000:
            return result

        encoded = base64.b64encode(image_bytes).decode("utf-8")

        result["telegram_avatar"] = (
            f"data:{image_type};base64,{encoded}"
        )

    except Exception:
        # Если Telegram недоступен, профиль продолжит работать
        pass

    return result


@app.route("/")
def home():
    return "♡ Wishes AemType server is running!"


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "project": "Wishes AemType"
    })


# Проверка прав пользователя
@app.route("/api/me", methods=["GET", "OPTIONS"])
def api_me():
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({
            "error": "Telegram authorization required"
        }), 401

    response = jsonify({
        "is_owner": user_id == OWNER_ID
    })

    response.headers["Cache-Control"] = "no-store"

    return response


# Получение списка желаний
@app.route("/api/wishes", methods=["GET", "OPTIONS"])
def api_get_wishes():
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({
            "error": "Telegram authorization required"
        }), 401

    items = get_wishes_full(OWNER_ID, user_id)

    result = [
        {
            "id": item[0],
            "title": item[1],
            "description": item[2],
            "price": item[3],
            "photo": item[4],
            "link": item[5],
            "category": item[6],
            "is_purchased": bool(item[7]),
            "is_reserved": bool(item[8]),
            "is_reserved_by_me": bool(item[9])
        }
        for item in items
    ]

    response = jsonify(result)
    response.headers["Cache-Control"] = "no-store"

    return response


# Добавление желания
@app.route("/api/wishes", methods=["POST", "OPTIONS"])
def api_add_wish():
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({
            "error": "Telegram authorization required"
        }), 401

    if user_id != OWNER_ID:
        return jsonify({"error": "Нет доступа"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data"}), 400

    title = data.get("title")
    description = data.get("description")
    price = data.get("price")
    photo = data.get("photo")
    link = data.get("link")
    category = data.get("category")

    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "Название обязательно"}), 400

    if len(title) > 200:
        return jsonify({"error": "Название слишком длинное"}), 400

    if description is not None and not isinstance(description, str):
        return jsonify({"error": "Некорректное описание"}), 400

    if price in ("", None):
        price = None
    else:
        try:
            price = float(price)

            if not math.isfinite(price) or price < 0 or price > 1000000000:
                raise ValueError

        except (ValueError, TypeError, OverflowError):
            return jsonify({"error": "Некорректная цена"}), 400

    if link:
        if not isinstance(link, str) or not link.startswith(
            ("https://", "http://")
        ):
            return jsonify({"error": "Некорректная ссылка"}), 400

    if photo == "":
        photo = None

    if photo is not None:
        if not isinstance(photo, str):
            return jsonify({"error": "Некорректная фотография"}), 400

        if not photo.startswith("data:image/"):
            return jsonify({
                "error": "Фотография должна быть изображением"
            }), 400

        if len(photo) > 2500000:
            return jsonify({
                "error": "Фотография слишком большая"
            }), 400

    if category is not None and not isinstance(category, str):
        return jsonify({"error": "Некорректная категория"}), 400

    wish_id = add_wish(
        owner_id=OWNER_ID,
        title=title.strip(),
        description=description,
        price=price,
        photo=photo,
        link=link,
        category=category
    )

    return jsonify({
        "success": True,
        "id": wish_id,
        "message": "Желание сохранено!"
    }), 201


# Удаление желания
@app.route(
    "/api/wishes/<int:wish_id>",
    methods=["DELETE", "OPTIONS"]
)
def api_delete_wish(wish_id):
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({
            "error": "Telegram authorization required"
        }), 401

    if user_id != OWNER_ID:
        return jsonify({"error": "Нет доступа"}), 403

    deleted = delete_wish(wish_id, OWNER_ID)

    if not deleted:
        return jsonify({
            "error": "Желание не найдено"
        }), 404

    return jsonify({
        "success": True,
        "message": "Желание удалено!"
    })


# Бронирование желания гостем
@app.route(
    "/api/wishes/<int:wish_id>/reserve",
    methods=["POST", "OPTIONS"]
)

def api_reserve_wish(wish_id):
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({
            "error": "Telegram authorization required"
        }), 401

    if user_id == OWNER_ID:
        return jsonify({
            "error": "Нельзя бронировать своё желание"
        }), 403

    if not reserve_wish(wish_id, OWNER_ID, user_id):
        return jsonify({
            "error": "Желание не найдено или уже недоступно"
        }), 409

    wish = get_wish(wish_id, OWNER_ID)

    if wish:
        notify_owner(wish[1], wish[2])

    return jsonify({
        "success": True,
        "message": "Желание забронировано!"
    }), 201

# Отмена бронирования
@app.route(
    "/api/wishes/<int:wish_id>/cancel",
    methods=["POST", "OPTIONS"]
)
def api_cancel_reservation(wish_id):
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({
            "error": "Telegram authorization required"
        }), 401

    if user_id == OWNER_ID:
        return jsonify({
            "error": "Администратор не может отменять бронирование гостя"
        }), 403

    cancelled = cancel_reservation(
        wish_id,
        OWNER_ID,
        user_id
    )

    if not cancelled:
        return jsonify({
            "error": "Вы не бронировали это желание"
        }), 409

    return jsonify({
        "success": True,
        "message": "Бронирование отменено!"
    })


# Получение профиля
@app.route("/api/profile", methods=["GET", "OPTIONS"])
def api_get_profile():
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({"error": "Нет доступа"}), 401

    profile = get_profile(OWNER_ID)

    if profile is None:
        profile = {
            "clothing_size": "",
            "height": ""
        }

    telegram_owner = get_telegram_owner()

    profile.update(telegram_owner)

    response = jsonify(profile)
    response.headers["Cache-Control"] = "no-store"

    return response


# Редактирование профиля
@app.route("/api/profile", methods=["POST", "OPTIONS"])
def api_save_profile():
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None or user_id != OWNER_ID:
        return jsonify({"error": "Нет доступа"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Некорректные данные"}), 400

    clothing_size = data.get("clothing_size", "")
    height = data.get("height", "")

    if not isinstance(clothing_size, str) or not isinstance(height, str):
        return jsonify({"error": "Некорректные данные"}), 400

    if len(clothing_size) > 50 or len(height) > 20:
        return jsonify({"error": "Слишком длинное значение"}), 400

    save_profile(
        OWNER_ID,
        clothing_size.strip(),
        height.strip()
    )

    return jsonify({
        "success": True,
        "message": "Профиль сохранён!"
    })


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "Запрос слишком большой"
    }), 413


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
