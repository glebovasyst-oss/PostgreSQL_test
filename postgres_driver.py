import os

import psycopg2
from psycopg2 import Error
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Загружаем переменные из .env, который лежит рядом с файлом проекта
load_dotenv()

# Конфигурация берётся из окружения.
# Локальное и удалённое подключение отличаются ТОЛЬКО значением DB_HOST в .env
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "test_2"),
    "user": os.getenv("DB_USER", "user"),
    "password": os.getenv("DB_PASSWORD", ""),
}


class PostgresDriver:
    def __init__(self, config: dict = DB_CONFIG):
        self.config = config

    def _connect(self):
        return psycopg2.connect(**self.config)

    def create_tables(self):
        """Создаёт таблицы users и orders со связью FK ON DELETE CASCADE."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                      id   SERIAL PRIMARY KEY,
                      name TEXT NOT NULL,
                      age  INT CHECK (age >= 0)
                    );
                """)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS orders (
                      id         SERIAL PRIMARY KEY,
                      user_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                      amount     NUMERIC(10,2) NOT NULL,
                      created_at TIMESTAMP DEFAULT NOW()
                    );
                """)

    def add_user(self, name: str, age: int) -> int:
        """Добавляет пользователя, возвращает его id (параметризованный запрос)."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (name, age) VALUES (%s, %s) RETURNING id;",
                    (name, age),
                )
                return cur.fetchone()[0]

    def add_order(self, user_id: int, amount: float) -> int:
        """Добавляет заказ для пользователя, возвращает id заказа."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO orders (user_id, amount) VALUES (%s, %s) RETURNING id;",
                    (user_id, amount),
                )
                return cur.fetchone()[0]

    def get_user_totals(self) -> list:
        """Сумма заказов по каждому пользователю (LEFT JOIN — все, даже без заказов)."""
        with self._connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT u.name,
                           COALESCE(SUM(o.amount), 0) AS total_amount
                    FROM users u
                    LEFT JOIN orders o ON o.user_id = u.id
                    GROUP BY u.id, u.name
                    ORDER BY total_amount DESC;
                """)
                return cur.fetchall()

    def get_users(self) -> list:
        """Возвращает всех пользователей."""
        with self._connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT id, name, age FROM users ORDER BY id;")
                return cur.fetchall()

    def get_orders(self) -> list:
        """Возвращает все заказы с именем клиента (JOIN)."""
        with self._connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT o.id, u.name, o.amount, o.created_at
                    FROM orders o
                    JOIN users u ON u.id = o.user_id
                    ORDER BY o.id;
                """)
                return cur.fetchall()

    def update_user_age(self, user_id: int, age: int):
        """Обновляет возраст пользователя (параметризованный запрос)."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE users SET age = %s WHERE id = %s;", (age, user_id))

    def update_order_amount(self, order_id: int, amount: float):
        """Обновляет сумму конкретного заказа."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE orders SET amount = %s WHERE id = %s;",
                    (amount, order_id),
                )

    def delete_user(self, user_id: int):
        """Удаляет пользователя; заказы удаляются каскадом."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM users WHERE id = %s;", (user_id,))

    def delete_orders_over(self, amount: float):
        """Удаляет заказы дороже указанной суммы."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM orders WHERE amount > %s;", (amount,))

    def get_expensive_orders(self, limit: int = 3) -> list:
        """Топ-N самых дорогих заказов с именем клиента."""
        with self._connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT u.name, o.amount, o.created_at
                    FROM orders o
                    JOIN users u ON u.id = o.user_id
                    ORDER BY o.amount DESC
                    LIMIT %s;
                """, (limit,))
                return cur.fetchall()

    def get_orders_stats(self) -> list:
        """Расширенная статистика: количество, сумма и средний чек по пользователям."""
        with self._connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT u.name,
                           COUNT(o.id)                  AS orders_count,
                           COALESCE(SUM(o.amount), 0)   AS total_amount,
                           COALESCE(AVG(o.amount), 0)   AS avg_amount
                    FROM users u
                    LEFT JOIN orders o ON o.user_id = u.id
                    GROUP BY u.id, u.name
                    ORDER BY total_amount DESC;
                """)
                return cur.fetchall()

    def get_total_revenue(self) -> float:
        """Общая выручка по всем заказам."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COALESCE(SUM(amount), 0) FROM orders;")
                return float(cur.fetchone()[0])

    def test_cascade(self):
        """Тест ON DELETE CASCADE: удаляет пользователя id=2 (если есть) и показывает итог."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM users WHERE id = 2;")
                deleted = cur.rowcount
        print(f"Удалено пользователей: {deleted}. Заказы с их user_id удалились каскадом.")

    def test_foreign_key(self):
        """Тест FK: попытка вставить заказ для несуществующего пользователя (должна быть ошибка)."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                try:
                    cur.execute(
                        "INSERT INTO orders (user_id, amount) VALUES (%s, %s) RETURNING id;",
                        (999, 100.00),
                    )
                    print("Неожиданно: заказ вставился, хотя user_id=999 не существует!")
                except Error as e:
                    print("Поймали ожидаемую ошибку FK:")
                    print(" ", str(e).splitlines()[0])
