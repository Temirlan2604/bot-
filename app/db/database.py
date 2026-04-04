from pathlib import Path
from sqlalchemy import create_engine, text
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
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

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS order_weeks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start_date TEXT,
                week_end_date TEXT,
                status TEXT NOT NULL DEFAULT 'closed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_id INTEGER NOT NULL,
                week_id INTEGER NOT NULL,
                created_by INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                total_amount INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (class_id) REFERENCES classes(id),
                FOREIGN KEY (week_id) REFERENCES order_weeks(id),
                FOREIGN KEY (created_by) REFERENCES users(id)
            )
        """))

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                day_of_week TEXT NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                price_at_order_time INTEGER NOT NULL DEFAULT 0,
                line_total INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """))

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_id INTEGER NOT NULL,
                week_id INTEGER NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT,
                created_by INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (class_id) REFERENCES classes(id),
                FOREIGN KEY (week_id) REFERENCES order_weeks(id),
                FOREIGN KEY (created_by) REFERENCES users(id)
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
            text("SELECT id FROM users WHERE telegram_id = :telegram_id"),
            {"telegram_id": starosta_telegram_id}
        ).fetchone()
        if not user_row:
            return False, "Пользователь с таким Telegram ID не найден. Пусть сначала нажмет /start."

        class_row = connection.execute(
            text("SELECT id FROM classes WHERE name = :name"),
            {"name": class_name}
        ).fetchone()
        if not class_row:
            return False, "Класс не найден."

        user_id = user_row[0]
        class_id = class_row[0]

        existing_class = connection.execute(
            text("SELECT id, name FROM classes WHERE starosta_user_id = :user_id"),
            {"user_id": user_id}
        ).fetchone()

        if existing_class and existing_class[0] != class_id:
            return False, f"Этот пользователь уже назначен старостой класса {existing_class[1]}."

        connection.execute(
            text("UPDATE users SET role = 'starosta' WHERE id = :user_id"),
            {"user_id": user_id}
        )
        connection.execute(
            text("UPDATE classes SET starosta_user_id = :user_id WHERE id = :class_id"),
            {"user_id": user_id, "class_id": class_id}
        )
    return True, "Староста успешно назначен."


def remove_starosta_from_class(class_name: str) -> tuple[bool, str]:
    with engine.begin() as connection:
        class_row = connection.execute(
            text("SELECT id, starosta_user_id FROM classes WHERE name = :name"),
            {"name": class_name}
        ).fetchone()

        if not class_row:
            return False, "Класс не найден."

        class_id, starosta_user_id = class_row
        if not starosta_user_id:
            return False, "У этого класса староста не назначен."

        connection.execute(
            text("UPDATE classes SET starosta_user_id = NULL WHERE id = :class_id"),
            {"class_id": class_id}
        )

        still_assigned = connection.execute(
            text("SELECT id FROM classes WHERE starosta_user_id = :user_id"),
            {"user_id": starosta_user_id}
        ).fetchone()

        if not still_assigned:
            connection.execute(
                text("UPDATE users SET role = 'guest' WHERE id = :user_id AND role = 'starosta'"),
                {"user_id": starosta_user_id}
            )

    return True, "Староста снят с класса."


def remove_kitchen_role(telegram_id: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        user_row = connection.execute(
            text("SELECT id, role FROM users WHERE telegram_id = :telegram_id"),
            {"telegram_id": telegram_id}
        ).fetchone()

        if not user_row:
            return False, "Пользователь не найден."

        user_id, role = user_row
        if role != "kitchen":
            return False, "У этого пользователя нет роли работника столовой."

        connection.execute(
            text("UPDATE users SET role = 'guest' WHERE id = :user_id"),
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


def get_active_products() -> list[tuple]:
    with engine.begin() as connection:
        rows = connection.execute(
            text("""
                SELECT id, name, description, price
                FROM products
                WHERE is_active = 1
                ORDER BY sort_order ASC, id ASC
            """)
        ).fetchall()
    return list(rows)


def get_product_by_id(product_id: int):
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                SELECT id, name, description, price, is_active
                FROM products
                WHERE id = :product_id
            """),
            {"product_id": product_id}
        ).fetchone()
    return row


def update_product_price(product_id: int, new_price: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE products
                SET price = :new_price
                WHERE id = :product_id
            """),
            {"new_price": new_price, "product_id": product_id}
        )

    if result.rowcount == 0:
        return False, "Товар не найден."
    return True, "Цена товара обновлена."


def set_product_active(product_id: int, is_active: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE products
                SET is_active = :is_active
                WHERE id = :product_id
            """),
            {"is_active": is_active, "product_id": product_id}
        )

    if result.rowcount == 0:
        return False, "Товар не найден."

    return True, "Статус товара обновлен."


def delete_product(product_id: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        used = connection.execute(
            text("""
                SELECT id
                FROM order_items
                WHERE product_id = :product_id
                LIMIT 1
            """),
            {"product_id": product_id}
        ).fetchone()

        if used:
            return False, "Товар уже есть в заказах. Лучше скрыть его, а не удалять."

        result = connection.execute(
            text("DELETE FROM products WHERE id = :product_id"),
            {"product_id": product_id}
        )

    if result.rowcount == 0:
        return False, "Товар не найден."

    return True, "Товар удален."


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


def open_new_order_week() -> tuple[bool, str]:
    with engine.begin() as connection:
        active_week = connection.execute(
            text("SELECT id FROM order_weeks WHERE status = 'open' ORDER BY id DESC LIMIT 1")
        ).fetchone()

        if active_week:
            return False, "Уже есть открытая неделя заказов."

        connection.execute(
            text("""
                INSERT INTO order_weeks (week_start_date, week_end_date, status)
                VALUES ('', '', 'open')
            """)
        )

    return True, "Неделя заказов открыта."


def close_current_order_week() -> tuple[bool, str]:
    with engine.begin() as connection:
        active_week = connection.execute(
            text("SELECT id FROM order_weeks WHERE status = 'open' ORDER BY id DESC LIMIT 1")
        ).fetchone()

        if not active_week:
            return False, "Сейчас нет открытой недели заказов."

        week_id = active_week[0]

        connection.execute(
            text("UPDATE order_weeks SET status = 'closed' WHERE id = :week_id"),
            {"week_id": week_id}
        )
        connection.execute(
            text("UPDATE orders SET status = 'closed' WHERE week_id = :week_id"),
            {"week_id": week_id}
        )

    return True, "Неделя заказов закрыта."


def get_current_week_status() -> str:
    with engine.begin() as connection:
        row = connection.execute(
            text("SELECT id, status FROM order_weeks ORDER BY id DESC LIMIT 1")
        ).fetchone()

    if not row:
        return "Неделя заказов еще не создавалась."

    week_id, status = row
    return f"Текущая неделя #{week_id}, статус: {status}"


def get_latest_week_id():
    with engine.begin() as connection:
        row = connection.execute(
            text("SELECT id FROM order_weeks ORDER BY id DESC LIMIT 1")
        ).fetchone()
    return row[0] if row else None


def get_or_create_order_for_starosta(telegram_id: int):
    with engine.begin() as connection:
        starosta_class = connection.execute(
            text("""
                SELECT c.id
                FROM classes c
                JOIN users u ON c.starosta_user_id = u.id
                WHERE u.telegram_id = :telegram_id
            """),
            {"telegram_id": telegram_id}
        ).fetchone()

        if not starosta_class:
            return None, "Класс старосты не найден."

        class_id = starosta_class[0]

        user_row = connection.execute(
            text("SELECT id FROM users WHERE telegram_id = :telegram_id"),
            {"telegram_id": telegram_id}
        ).fetchone()

        if not user_row:
            return None, "Пользователь не найден."

        user_id = user_row[0]

        open_week = connection.execute(
            text("SELECT id FROM order_weeks WHERE status = 'open' ORDER BY id DESC LIMIT 1")
        ).fetchone()

        if not open_week:
            return None, "Сейчас нет открытой недели заказов."

        week_id = open_week[0]

        existing_order = connection.execute(
            text("""
                SELECT id
                FROM orders
                WHERE class_id = :class_id AND week_id = :week_id
                ORDER BY id DESC
                LIMIT 1
            """),
            {"class_id": class_id, "week_id": week_id}
        ).fetchone()

        if existing_order:
            return existing_order[0], "Заказ найден."

        result = connection.execute(
            text("""
                INSERT INTO orders (class_id, week_id, created_by, status, total_amount)
                VALUES (:class_id, :week_id, :created_by, 'draft', 0)
            """),
            {"class_id": class_id, "week_id": week_id, "created_by": user_id}
        )

        return result.lastrowid, "Заказ создан."


def add_order_item(order_id: int, day_of_week: str, product_id: int, quantity: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        product = connection.execute(
            text("SELECT id, price, is_active FROM products WHERE id = :product_id"),
            {"product_id": product_id}
        ).fetchone()

        if not product:
            return False, "Товар не найден."

        _, price, is_active = product
        if not is_active:
            return False, "Этот товар сейчас недоступен."

        line_total = price * quantity

        connection.execute(
            text("""
                INSERT INTO order_items (
                    order_id, day_of_week, product_id, quantity, price_at_order_time, line_total
                )
                VALUES (
                    :order_id, :day_of_week, :product_id, :quantity, :price_at_order_time, :line_total
                )
            """),
            {
                "order_id": order_id,
                "day_of_week": day_of_week,
                "product_id": product_id,
                "quantity": quantity,
                "price_at_order_time": price,
                "line_total": line_total,
            }
        )

        total_row = connection.execute(
            text("SELECT COALESCE(SUM(line_total), 0) FROM order_items WHERE order_id = :order_id"),
            {"order_id": order_id}
        ).fetchone()

        total_amount = total_row[0] if total_row else 0

        connection.execute(
            text("""
                UPDATE orders
                SET total_amount = :total_amount,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :order_id
            """),
            {"total_amount": total_amount, "order_id": order_id}
        )

    return True, "Позиция добавлена в заказ."


def get_latest_order_row_by_telegram_id(telegram_id: int):
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                SELECT o.id, o.total_amount, c.name
                FROM orders o
                JOIN classes c ON o.class_id = c.id
                JOIN users u ON o.created_by = u.id
                WHERE u.telegram_id = :telegram_id
                ORDER BY o.id DESC
                LIMIT 1
            """),
            {"telegram_id": telegram_id}
        ).fetchone()
    return row


def get_order_items_by_order_id(order_id: int) -> list[tuple]:
    with engine.begin() as connection:
        items = connection.execute(
            text("""
                SELECT oi.id, oi.day_of_week, p.name, oi.quantity, oi.price_at_order_time, oi.line_total
                FROM order_items oi
                JOIN products p ON oi.product_id = p.id
                WHERE oi.order_id = :order_id
                ORDER BY oi.id ASC
            """),
            {"order_id": order_id}
        ).fetchall()
    return list(items)


def get_order_summary_by_telegram_id(telegram_id: int) -> str:
    order_row = get_latest_order_row_by_telegram_id(telegram_id)
    if not order_row:
        return "У тебя пока нет заказа."

    order_id, total_amount, class_name = order_row
    items = get_order_items_by_order_id(order_id)

    if not items:
        return f"Заказ класса {class_name} пока пуст."

    lines = [f"Заказ класса {class_name}:\n"]
    current_day = None

    for _, day_of_week, product_name, quantity, price, line_total in items:
        if day_of_week != current_day:
            current_day = day_of_week
            lines.append(f"\n{day_of_week}:")
        lines.append(f"- {product_name}: {quantity} шт. × {price} тг = {line_total} тг")

    lines.append(f"\nИтого: {total_amount} тг")
    return "\n".join(lines)


def get_order_items_for_delete_by_telegram_id(telegram_id: int) -> str:
    order_row = get_latest_order_row_by_telegram_id(telegram_id)
    if not order_row:
        return "У тебя пока нет заказа."

    order_id, _, class_name = order_row
    items = get_order_items_by_order_id(order_id)

    if not items:
        return f"Заказ класса {class_name} пока пуст."

    lines = ["Введи ID позиции, которую нужно удалить:\n"]
    for item_id, day_of_week, product_name, quantity, price, line_total in items:
        lines.append(
            f"{item_id}. {day_of_week} — {product_name}: {quantity} шт. × {price} тг = {line_total} тг"
        )
    return "\n".join(lines)


def recalc_order_total(order_id: int) -> None:
    with engine.begin() as connection:
        total_row = connection.execute(
            text("SELECT COALESCE(SUM(line_total), 0) FROM order_items WHERE order_id = :order_id"),
            {"order_id": order_id}
        ).fetchone()
        total_amount = total_row[0] if total_row else 0

        connection.execute(
            text("""
                UPDATE orders
                SET total_amount = :total_amount,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :order_id
            """),
            {"total_amount": total_amount, "order_id": order_id}
        )


def delete_order_item_by_item_id_and_telegram_id(item_id: int, telegram_id: int) -> tuple[bool, str]:
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                SELECT oi.order_id
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.id
                JOIN users u ON o.created_by = u.id
                WHERE oi.id = :item_id AND u.telegram_id = :telegram_id
            """),
            {"item_id": item_id, "telegram_id": telegram_id}
        ).fetchone()

        if not row:
            return False, "Позиция не найдена."

        order_id = row[0]

        connection.execute(
            text("DELETE FROM order_items WHERE id = :item_id"),
            {"item_id": item_id}
        )

    recalc_order_total(order_id)
    return True, "Позиция удалена."


def clear_order_by_telegram_id(telegram_id: int) -> tuple[bool, str]:
    order_row = get_latest_order_row_by_telegram_id(telegram_id)
    if not order_row:
        return False, "У тебя пока нет заказа."

    order_id = order_row[0]

    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM order_items WHERE order_id = :order_id"),
            {"order_id": order_id}
        )

    recalc_order_total(order_id)
    return True, "Заказ очищен."


def add_review_by_telegram_id(telegram_id: int, rating: int, comment: str) -> tuple[bool, str]:
    with engine.begin() as connection:
        class_row = connection.execute(
            text("""
                SELECT c.id
                FROM classes c
                JOIN users u ON c.starosta_user_id = u.id
                WHERE u.telegram_id = :telegram_id
            """),
            {"telegram_id": telegram_id}
        ).fetchone()

        if not class_row:
            return False, "Класс старосты не найден."

        user_row = connection.execute(
            text("SELECT id FROM users WHERE telegram_id = :telegram_id"),
            {"telegram_id": telegram_id}
        ).fetchone()

        latest_week_id = get_latest_week_id()

        if not user_row or not latest_week_id:
            return False, "Не удалось сохранить отзыв."

        class_id = class_row[0]
        user_id = user_row[0]

        connection.execute(
            text("""
                INSERT INTO reviews (class_id, week_id, rating, comment, created_by)
                VALUES (:class_id, :week_id, :rating, :comment, :created_by)
            """),
            {
                "class_id": class_id,
                "week_id": latest_week_id,
                "rating": rating,
                "comment": comment,
                "created_by": user_id,
            }
        )

    return True, "Отзыв сохранен."


def get_all_reviews_text() -> str:
    with engine.begin() as connection:
        rows = connection.execute(
            text("""
                SELECT c.name, r.rating, r.comment, u.full_name
                FROM reviews r
                JOIN classes c ON r.class_id = c.id
                JOIN users u ON r.created_by = u.id
                ORDER BY r.id DESC
            """)
        ).fetchall()

    if not rows:
        return "Пока отзывов нет."

    lines = ["Отзывы:\n"]
    for class_name, rating, comment, full_name in rows:
        lines.append(
            f"Класс: {class_name}\n"
            f"Оценка: {rating}\n"
            f"Комментарий: {comment or '-'}\n"
            f"Отправил: {full_name}\n"
        )
    return "\n".join(lines)


def export_orders_to_excel() -> str | None:
    latest_week_id = get_latest_week_id()
    if not latest_week_id:
        return None

    export_dir = Path("exports")
    export_dir.mkdir(exist_ok=True)

    file_path = export_dir / f"orders_week_{latest_week_id}.xlsx"

    wb = Workbook()
    ws1 = wb.active
    ws1.title = "По позициям"
    ws1.append(["Класс", "День", "Товар", "Количество", "Цена", "Сумма"])

    with engine.begin() as connection:
        rows = connection.execute(
            text("""
                SELECT c.name, oi.day_of_week, p.name, oi.quantity, oi.price_at_order_time, oi.line_total
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.id
                JOIN classes c ON o.class_id = c.id
                JOIN products p ON oi.product_id = p.id
                WHERE o.week_id = :week_id
                ORDER BY c.name, oi.day_of_week, p.name
            """),
            {"week_id": latest_week_id}
        ).fetchall()

        for row in rows:
            ws1.append(list(row))

        ws2 = wb.create_sheet("Сводка")
        ws2.append(["День", "Товар", "Общее количество", "Общая сумма"])

        summary_rows = connection.execute(
            text("""
                SELECT oi.day_of_week, p.name, SUM(oi.quantity), SUM(oi.line_total)
                FROM order_items oi
                JOIN products p ON oi.product_id = p.id
                JOIN orders o ON oi.order_id = o.id
                WHERE o.week_id = :week_id
                GROUP BY oi.day_of_week, p.name
                ORDER BY oi.day_of_week, p.name
            """),
            {"week_id": latest_week_id}
        ).fetchall()

        for row in summary_rows:
            ws2.append(list(row))

        ws3 = wb.create_sheet("Отзывы")
        ws3.append(["Класс", "Оценка", "Комментарий", "Автор"])

        review_rows = connection.execute(
            text("""
                SELECT c.name, r.rating, r.comment, u.full_name
                FROM reviews r
                JOIN classes c ON r.class_id = c.id
                JOIN users u ON r.created_by = u.id
                WHERE r.week_id = :week_id
                ORDER BY r.id DESC
            """),
            {"week_id": latest_week_id}
        ).fetchall()

        for row in review_rows:
            ws3.append(list(row))

    for sheet in wb.worksheets:
        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center")
        for column_cells in sheet.columns:
            max_len = 0
            col_letter = column_cells[0].column_letter
            for cell in column_cells:
                val = "" if cell.value is None else str(cell.value)
                max_len = max(max_len, len(val))
            sheet.column_dimensions[col_letter].width = min(max_len + 2, 40)

    wb.save(file_path)
    return str(file_path)