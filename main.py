from psycopg2 import Error

from postgres_driver import PostgresDriver


def print_list(rows, title: str, fmt: str):
    print(f"\n{title}")
    print("-" * 50)
    for row in rows:
        print(fmt.format(**row))
    if not rows:
        print("(пусто)")


def print_totals(rows):
    print("\nСумма заказов по пользователям (по убыванию):")
    print("-" * 40)
    for row in rows:
        print(f"{row['name']} — {row['total_amount']:.2f}")


def print_menu():
    print("\n" + "=" * 50)
    print("МЕНЮ — выбери действие:")
    print("=" * 50)
    print(" 1. Создать таблицы (create_tables)")
    print(" 2. Наполнить тестовыми данными (3 юзера, 3 заказа)")
    print(" 3. Суммы заказов по пользователям (JOIN + SUM)")
    print(" 4. Расширенная статистика (COUNT + SUM + AVG)")
    print(" 5. Список всех пользователей")
    print(" 6. Список всех заказов (JOIN)")
    print(" 7. Топ-3 самых дорогих заказа")
    print(" 8. Общая выручка (SUM)")
    print(" 9. Обновить возраст пользователя (UPDATE)")
    print("10. Обновить сумму заказа (UPDATE)")
    print("11. Удалить заказы дороже N (DELETE)")
    print("12. Удалить пользователя (DELETE + проверка CASCADE)")
    print("13. Тест каскадного удаления (ON DELETE CASCADE)")
    print("14. Тест внешнего ключа (вставка с user_id=999)")
    print(" 0. Выход")
    print("=" * 50)


def main():
    db = PostgresDriver()

    try:
        # Таблицы создаются сразу — так меню всегда готово к работе
        db.create_tables()
        print("Таблицы готовы.")

        while True:
            print_menu()
            choice = input("Введи номер: ").strip()

            if choice == "1":
                db.create_tables()
                print("Таблицы созданы (или уже существовали).")

            elif choice == "2":
                with db._connect() as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT COUNT(*) FROM users;")
                        users_count = cur.fetchone()[0]
                if users_count == 0:
                    alice_id = db.add_user("Alice", 28)
                    bob_id = db.add_user("Bob", 35)
                    carol_id = db.add_user("Carol", 22)  # без заказов
                    db.add_order(alice_id, 499.90)
                    db.add_order(alice_id, 750.00)
                    db.add_order(bob_id, 300.50)
                    print(f"Добавлены пользователи id={alice_id}, {bob_id}, {carol_id} и заказы.")
                else:
                    print("Пользователи уже есть, вставку пропускаем.")

            elif choice == "3":
                print_totals(db.get_user_totals())

            elif choice == "4":
                print_list(
                    db.get_orders_stats(),
                    "Статистика по пользователям:",
                    "{name}: заказов {orders_count}, сумма {total_amount:.2f}, средний чек {avg_amount:.2f}",
                )

            elif choice == "5":
                print_list(db.get_users(), "Пользователи:", "id={id}: {name}, {age} лет")

            elif choice == "6":
                print_list(
                    db.get_orders(),
                    "Заказы:",
                    "id={id}: {name} — {amount:.2f} ({created_at:%Y-%m-%d})",
                )

            elif choice == "7":
                print_list(
                    db.get_expensive_orders(3),
                    "Топ-3 самых дорогих заказа:",
                    "{name} — {amount:.2f}",
                )

            elif choice == "8":
                print(f"\nОбщая выручка: {db.get_total_revenue():.2f}")

            elif choice == "9":
                users = db.get_users()
                print_list(users, "Пользователи:", "id={id}: {name}, {age} лет")
                uid = input("id пользователя: ").strip()
                age = input("новый возраст: ").strip()
                db.update_user_age(int(uid), int(age))
                print("Возраст обновлён.")

            elif choice == "10":
                orders = db.get_orders()
                print_list(orders, "Заказы:", "id={id}: {name} — {amount:.2f}")
                oid = input("id заказа: ").strip()
                amount = input("новая сумма: ").strip()
                db.update_order_amount(int(oid), float(amount))
                print("Сумма обновлена.")

            elif choice == "11":
                amount = input("Удалить заказы дороже: ").strip()
                db.delete_orders_over(float(amount))
                print("Заказы удалены (если были дороже этой суммы).")

            elif choice == "12":
                users = db.get_users()
                print_list(users, "Пользователи:", "id={id}: {name}, {age} лет")
                uid = input("id пользователя для удаления: ").strip()
                db.delete_user(int(uid))
                print("Пользователь удалён. Его заказы удалились каскадом.")
                print_totals(db.get_user_totals())

            elif choice == "13":
                db.test_cascade()
                print_totals(db.get_user_totals())

            elif choice == "14":
                db.test_foreign_key()

            elif choice == "0":
                print("Выход. Соединения закрываются автоматически.")
                break

            else:
                print("Нет такого пункта, попробуй ещё раз.")

    except Error as e:
        print("Ошибка PostgreSQL:", e)
    except Exception as e:
        print("Непредвиденная ошибка:", e)
    finally:
        print("Выполнение завершено. Соединения закрываются автоматически.")


if __name__ == "__main__":
    main()
