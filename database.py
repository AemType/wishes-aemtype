
import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL не найден в файле .env")


def connect():
    return psycopg.connect(DATABASE_URL)


def create_tables():
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wishes (
                id BIGSERIAL PRIMARY KEY,
                owner_id BIGINT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                price DOUBLE PRECISION,
                photo TEXT,
                link TEXT,
                category TEXT,
                is_purchased INTEGER DEFAULT 0,
                is_reserved INTEGER DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                id BIGSERIAL PRIMARY KEY,
                wish_id BIGINT NOT NULL UNIQUE,
                user_id BIGINT NOT NULL,
                FOREIGN KEY (wish_id) REFERENCES wishes(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                owner_id BIGINT PRIMARY KEY,
                amount DOUBLE PRECISION DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                owner_id BIGINT PRIMARY KEY,
                clothing_size TEXT,
                height TEXT
            )
        """)

# Добавление желания
def add_wish(owner_id, title, description, price, photo, link, category):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO wishes (
                owner_id, title, description, price,
                photo, link, category
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            owner_id, title, description,
            price, photo, link, category
        ))

        return cursor.fetchone()[0]


# Краткий список для Telegram-бота
def get_wishes(owner_id):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            SELECT id, title, price
            FROM wishes
            WHERE owner_id = %s
            ORDER BY id DESC
        """, (owner_id,))

        return cursor.fetchall()


# Полный список для сайта
def get_wishes_full(owner_id, user_id=None):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            SELECT
                w.id,
                w.title,
                w.description,
                w.price,
                w.photo,
                w.link,
                w.category,
                w.is_purchased,
                w.is_reserved,
                COALESCE(r.user_id = %s, FALSE) AS is_reserved_by_me
            FROM wishes w
            LEFT JOIN reservations r ON r.wish_id = w.id
            WHERE w.owner_id = %s
            ORDER BY w.id DESC
        """, (user_id, owner_id))

        return cursor.fetchall()


# Получение одного желания
def get_wish(wish_id, owner_id):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            SELECT id, title, price
            FROM wishes
            WHERE id = %s AND owner_id = %s
        """, (wish_id, owner_id))

        return cursor.fetchone()


# Удаление желания
def delete_wish(wish_id, owner_id):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            SELECT id FROM wishes
            WHERE id = %s AND owner_id = %s
        """, (wish_id, owner_id))

        if cursor.fetchone() is None:
            return False

        cursor.execute("""
            DELETE FROM reservations
            WHERE wish_id = %s
        """, (wish_id,))

        cursor.execute("""
            DELETE FROM wishes
            WHERE id = %s AND owner_id = %s
        """, (wish_id, owner_id))

        return cursor.rowcount > 0


# Бронирование желания гостем
def reserve_wish(wish_id, owner_id, user_id):
    if user_id == owner_id:
        return False

    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            UPDATE wishes
            SET is_reserved = 1
            WHERE id = %s
              AND owner_id = %s
              AND COALESCE(is_reserved, 0) = 0
              AND COALESCE(is_purchased, 0) = 0
            RETURNING id
        """, (wish_id, owner_id))

        if cursor.fetchone() is None:
            return False

        cursor.execute("""
            INSERT INTO reservations (wish_id, user_id)
            VALUES (%s, %s)
        """, (wish_id, user_id))

        return True


# Отмена бронирования только его владельцем
def cancel_reservation(wish_id, owner_id, user_id):
    if user_id == owner_id:
        return False

    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            DELETE FROM reservations AS r
            USING wishes AS w
            WHERE r.wish_id = w.id
              AND r.wish_id = %s
              AND r.user_id = %s
              AND w.owner_id = %s
            RETURNING r.wish_id
        """, (wish_id, user_id, owner_id))

        if cursor.fetchone() is None:
            return False

        cursor.execute("""
            UPDATE wishes
            SET is_reserved = 0
            WHERE id = %s AND owner_id = %s
        """, (wish_id, owner_id))

        return cursor.rowcount > 0

# Получение профиля
def get_profile(owner_id):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            SELECT clothing_size, height
            FROM profiles
            WHERE owner_id = %s
        """, (owner_id,))

        profile = cursor.fetchone()

        if profile is None:
            return {
                "clothing_size": "",
                "height": ""
            }

        return {
            "clothing_size": profile[0] or "",
            "height": profile[1] or ""
        }


# Сохранение профиля
def save_profile(owner_id, clothing_size, height):
    with connect() as db:
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO profiles (
                owner_id, clothing_size, height
            )
            VALUES (%s, %s, %s)
            ON CONFLICT (owner_id)
            DO UPDATE SET
                clothing_size = EXCLUDED.clothing_size,
                height = EXCLUDED.height
        """, (owner_id, clothing_size, height))
if __name__ == "__main__":
    create_tables()
    print("♡ База данных Wishes AemType создана!")
