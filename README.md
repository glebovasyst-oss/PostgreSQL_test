# Homework: PostgreSQL + Python (psycopg2)

Учебный проект: работа с PostgreSQL из Python — создание таблиц,
связи с внешним ключом (ON DELETE CASCADE), параметризованные запросы,
агрегации (JOIN + SUM + GROUP BY) и обработка исключений.

## Структура проекта

- `main.py` — интерактивное меню для проверки всех операций;
- `postgres_driver.py` — класс `PostgresDriver` с методами CRUD и отчётами;
- `.env.example` — шаблон переменных окружения (скопировать в `.env`).

## Как запустить

1. Клонировать репозиторий:
   ```bash
   git clone <ссылка-на-репозиторий>
   cd homework
