import os
import math

from flask import Flask, jsonify, request
from dotenv import load_dotenv
from init_data_py import validate_by_hash, errors

from database import (
    create_tables,
    get_wishes_full,
    add_wish,
    delete_wish,
    reserve_wish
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
        return jsonify({"error": "Telegram authorization required"}), 401

    response = jsonify({
        "is_owner": user_id == OWNER_ID
    })

    response.headers["Cache-Control"] = "no-store"
    return response


# Получение списка желаний владельца
@app.route("/api/wishes", methods=["GET", "OPTIONS"])
def api_get_wishes():
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({"error": "Telegram authorization required"}), 401

    items = get_wishes_full(OWNER_ID)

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
            "is_reserved": bool(item[8])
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
        return jsonify({"error": "Telegram authorization required"}), 401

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
        if not isinstance(link, str) or not link.startswith(("https://", "http://")):
            return jsonify({"error": "Некорректная ссылка"}), 400

    if photo is not None:
        if not isinstance(photo, str):
            return jsonify({"error": "Некорректная фотография"}), 400

        if not photo.startswith("data:image/"):
            return jsonify({"error": "Фотография должна быть изображением"}), 400

        if len(photo) > 2500000:
            return jsonify({"error": "Фотография слишком большая"}), 400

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
@app.route("/api/wishes/<int:wish_id>", methods=["DELETE", "OPTIONS"])
def api_delete_wish(wish_id):
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({"error": "Telegram authorization required"}), 401

    if user_id != OWNER_ID:
        return jsonify({"error": "Нет доступа"}), 403

    deleted = delete_wish(wish_id, OWNER_ID)

    if not deleted:
        return jsonify({"error": "Желание не найдено"}), 404

    return jsonify({
        "success": True,
        "message": "Желание удалено!"
    })


# Бронирование желания гостем
@app.route("/api/wishes/<int:wish_id>/reserve", methods=["POST", "OPTIONS"])
def api_reserve_wish(wish_id):
    if request.method == "OPTIONS":
        return "", 204

    user_id = get_authorized_user()

    if user_id is None:
        return jsonify({"error": "Telegram authorization required"}), 401

    if user_id == OWNER_ID:
        return jsonify({"error": "Нельзя бронировать своё желание"}), 403

    if not reserve_wish(wish_id, OWNER_ID, user_id):
        return jsonify({
            "error": "Желание не найдено или уже недоступно"
        }), 409

    return jsonify({
        "success": True,
        "message": "Желание забронировано!"
    }), 201


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({"error": "Запрос слишком большой"}), 413


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )import os

from flask import Flask, jsonify, request
from dotenv import load_dotenv
from init_data_py import validate_by_hash, errors

from database import (
    create_tables,
    get_wishes_full,
    add_wish,
    delete_wish
)

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден в файле .env")

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

ALLOWED_ORIGIN = "https://aemtype.github.io"

create_tables()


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


@app.route("/")
def home():
    return "♡ Wishes AemType server is running!"


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "project": "Wishes AemType"
    })


# Получение списка желаний
@app.route("/api/wishes", methods=["GET", "OPTIONS"])
def api_get_wishes():
    if request.method == "OPTIONS":
        return "", 204

    owner_id = get_authorized_user()

    if owner_id is None:
        return jsonify({"error": "Telegram authorization required"}), 401

    items = get_wishes_full(owner_id)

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
            "is_reserved": bool(item[8])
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

    owner_id = get_authorized_user()

    if owner_id is None:
        return jsonify({"error": "Telegram authorization required"}), 401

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
            if price < 0 or price > 1000000000:
                raise ValueError
        except (ValueError, TypeError):
            return jsonify({"error": "Некорректная цена"}), 400

    if link:
        if not isinstance(link, str) or not link.startswith(("https://", "http://")):
            return jsonify({"error": "Некорректная ссылка"}), 400

    if photo is not None:
        if not isinstance(photo, str):
            return jsonify({"error": "Некорректная фотография"}), 400

        if not photo.startswith("data:image/"):
            return jsonify({"error": "Фотография должна быть изображением"}), 400

        if len(photo) > 2500000:
            return jsonify({"error": "Фотография слишком большая"}), 400

    if category is not None and not isinstance(category, str):
        return jsonify({"error": "Некорректная категория"}), 400

    wish_id = add_wish(
        owner_id=owner_id,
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
@app.route("/api/wishes/<int:wish_id>", methods=["DELETE", "OPTIONS"])
def api_delete_wish(wish_id):
    if request.method == "OPTIONS":
        return "", 204

    owner_id = get_authorized_user()

    if owner_id is None:
        return jsonify({"error": "Telegram authorization required"}), 401

    deleted = delete_wish(wish_id, owner_id)

    if not deleted:
        return jsonify({"error": "Желание не найдено"}), 404

    return jsonify({
        "success": True,
        "message": "Желание удалено!"
    })


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({"error": "Запрос слишком большой"}), 413


if os.name == "main":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
