# health and fitness club, run with python main.py
# connection comes from DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD
import os

import psycopg2

import admin_menu
import member_menu
import trainer_menu


def connect():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "postgres"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", ""),
    )


def trainer_login(conn):
    try:
        trainer_id = int(input("Trainer ID: ").strip())
    except ValueError:
        print("  Please enter a whole number.")
        return
    with conn.cursor() as cur:
        cur.execute("SELECT first_name FROM trainer WHERE trainer_id = %s;", (trainer_id,))
        row = cur.fetchone()
    if row is None:
        print("  No trainer with that ID.")
        return
    print("  Hi %s." % row[0])
    try:
        trainer_menu.trainer_menu(conn, trainer_id)
    except EOFError:  # ctrl+d leaves the menu like the other roles
        print()


def main():
    conn = connect()
    try:
        while True:
            print("\n + + Health and Fitness Club + + ")
            print("1. Member")
            print("2. Trainer")
            print("3. Admin")
            print("0. Exit")
            try:
                choice = input("Choose: ").strip()
            except EOFError:
                break
            if choice == "1":
                member_menu.run(conn)
            elif choice == "2":
                trainer_login(conn)
            elif choice == "3":
                admin_menu.run(conn)
            elif choice == "0":
                break
            else:
                print("  Not an option.")
    finally:
        conn.close()
    print("Goodbye.")


if __name__ == "__main__":
    main()
