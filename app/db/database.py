from sqlalchemy import create_engine, text
from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, echo=False, future=True)


def init_db() -> None:
    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id BIGINT NOT NULL UNIQUE,
                full_name TEXT,
                username TEXT,
                role TEXT NOT NULL DEFAULT 'guest',
                is_active BOOLEAN NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                shift INTEGER NOT NULL DEFAULT 1,
                starosta_user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (starosta_user_id) REFERENCES users(id)
            )
        """))

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price INTEGER NOT NULL DEFAULT 0,
                is_active BOOLEAN NOT NULL DEFAULT 1,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))


def upsert_user(telegram_id: int, full_name: str, username: str | None) -> None:
    with engine.begin() as connection:
        existing = connection.execute(
            text("SELECT id FROM users WHERE telegram_id = :telegram_id"),
            {"telegram_id": telegram_id}
        ).fetchone()

        if existing:
            connection.execute(
                text("""
                    UPDATE users
                    SET full_name = :full_name,
                        username = :username
                    WHERE telegram_id = :telegram_id
                """),
                {
                    "telegram_id": telegram_id,
                    "full_name": full_name,
                    "username": username,
                }
            )
        else:
            connection.execute(
                text("""
                    INSERT INTO users (telegram_id, full_name, username, role)
                    VALUES (:telegram_id, :full_name, :username, 'guest')
                """),
                {
                    "telegram_id": telegram_id,
                    "full_name": full_name,
                    "username": username,
                }
            )


def get_user_role(telegram_id: int) -> str:
    with engine.begin() as connection:
        row = connection.execute(
            text("SELECT role FROM users WHERE telegram_id = :telegram_id"),
            {"telegram_id": telegram_id}
        ).fetchone()

    return row[0] if row else "guest"


def set_user_role(telegram_id: int, role: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE users
                SET role = :role
                WHERE telegram_id = :telegram_id
            """),
            {"telegram_id": telegram_id, "role": role}
        )


def add_product(name: str, description: str, price: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO products (name, description, price, is_active, sort_order)
                VALUES (:name, :description, :price, 1, 0)
            """),
            {
                "name": name,
                "description": description,
                "price": price,
            }
        )


def get_all_products() -> list[tuple]:
    with engine.begin() as connection:
        rows = connection.execute(
            text("""
                SELECT id, name, description, price, is_active
                FROM products
                ORDER BY sort_order ASC, id ASC
            """)
        ).fetchall()

    return list(rows)