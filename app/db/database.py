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


def set_user_role(telegram_id: int, role: str) -> bool:
    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE users
                SET role = :role
                WHERE telegram_id = :telegram_id
            """),
            {"telegram_id": telegram_id, "role": role}
        )
    return result.rowcount > 0


def get_all_users() -> list[tuple]:
    with engine.begin() as connection:
        rows = connection.execute(
            text("""
                SELECT id, telegram_id, full_name, username, role, is_active
                FROM users
                ORDER BY id ASC
            """)
        ).fetchall()
    return list(rows)


def add_class(name: str, shift: int) -> bool:
    with engine.begin() as connection:
        existing = connection.execute(
            text("SELECT id FROM classes WHERE name = :name"),
            {"name": name}
        ).fetchone()

        if existing:
            return False

        connection.execute(
            text("""
                INSERT INTO classes (name, shift)
                VALUES (:name, :shift)
            """),
            {"name": name, "shift": shift}
        )
    return True


def get_all_classes() -> list[tuple]:
    with engine.begin() as connection:
        rows = connection.execute(text("""
            SELECT c.id, c.name, c.shift, u.full_name, u.telegram_id
            FROM classes c
            LEFT JOIN users u ON c.starosta_user_id = u.id
            ORDER BY c.name ASC
        """)).fetchall()
    return list(rows)


def assign_starosta_to_class(starosta_telegram_id: int, class_name: str) -> tuple[bool, str]:
    with engine.begin() as connection:
        user_row = connection.execute(
            text("""
                SELECT id, role
                FROM users
                WHERE telegram_id = :telegram_id
            """),
            {"telegram_id": starosta_telegram_id}
        ).fetchone()

        if not user_row:
            return False, "Пользователь с таким Telegram ID не найден. Пусть сначала нажмет /start."

        class_row = connection.execute(
            text("""
                SELECT id
                FROM classes
                WHERE name = :name
            """),
            {"name": class_name}
        ).fetchone()

        if not class_row:
            return False, "Класс не найден."

        user_id = user_row[0]
        class_id = class_row[0]

        existing_class = connection.execute(
            text("""
                SELECT id, name
                FROM classes
                WHERE starosta_user_id = :user_id
            """),
            {"user_id": user_id}
        ).fetchone()

        if existing_class and existing_class[0] != class_id:
            return False, f"Этот пользователь уже назначен старостой класса {existing_class[1]}."

        connection.execute(
            text("""
                UPDATE users
                SET role = 'starosta'
                WHERE id = :user_id
            """),
            {"user_id": user_id}
        )

        connection.execute(
            text("""
                UPDATE classes
                SET starosta_user_id = :user_id
                WHERE id = :class_id
            """),
            {"user_id": user_id, "class_id": class_id}
        )

    return True, "Староста успешно назначен."


def remove_starosta_from_class(class_name: str) -> tuple[bool, str]:
    with engine.begin() as connection:
        class_row = connection.execute(
            text("""
                SELECT id, starosta_user_id
                FROM classes
                WHERE name = :name
            """),
            {"name": class_name}
        ).fetchone()

        if not class_row:
            return False, "Класс не найден."

        class_id, starosta_user_id = class_row

        if not starosta_user_id:
            return False, "У этого класса староста не назначен."

        connection.execute(
            text("""
                UPDATE classes
                SET starosta_user_id = NULL
                WHERE id = :class_id
            """),
            {"class_id": class_id}
        )

        still_assigned = connection.execute(
            text("""
                SELECT id
                FROM classes
                WHERE starosta_user_id = :user_id
            """),
            {"user_id": starosta_user_id}
        ).fetchone()

        if not still_assigned:
            connection.execute(
                text("""
                    UPDATE users
                    SET role = 'guest'
                    WHERE id = :user_id AND role = 'starosta'
                """),
                {"user_id": starosta_user_id}
            )

    return True, "Староста снят с класса."


def remove_kitchen_role(telegram_id: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        user_row = connection.execute(
            text("""
                SELECT id, role
                FROM users
                WHERE telegram_id = :telegram_id
            """),
            {"telegram_id": telegram_id}
        ).fetchone()

        if not user_row:
            return False, "Пользователь не найден."

        user_id, role = user_row

        if role != "kitchen":
            return False, "У этого пользователя нет роли работника столовой."

        connection.execute(
            text("""
                UPDATE users
                SET role = 'guest'
                WHERE id = :user_id
            """),
            {"user_id": user_id}
        )

    return True, "Роль работника столовой убрана."


def add_product(name: str, description: str, price: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO products (name, description, price, is_active, sort_order)
                VALUES (:name, :description, :price, 1, 0)
            """),
            {"name": name, "description": description, "price": price}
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


def get_starosta_class_by_user_telegram_id(telegram_id: int):
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                SELECT c.id, c.name, c.shift
                FROM classes c
                JOIN users u ON c.starosta_user_id = u.id
                WHERE u.telegram_id = :telegram_id
            """),
            {"telegram_id": telegram_id}
        ).fetchone()
    return row