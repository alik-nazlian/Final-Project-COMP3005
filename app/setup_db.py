# builds the whole database from the sql files, in the order they need
#   python setup_db.py         creates everything
#   python setup_db.py reset   wipes the tables first, then creates everything
# connection comes from DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD
import os
import sys

import psycopg2


def read(name):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding="utf-8") as f:
        return f.read()


def split_at(text, marker):
    i = text.index(marker)
    return text[:i], text[i:]


def main():
    member_a, member_b = split_at(read("member_ddl.sql"), "-- PART B")
    member_dml_a, member_dml_b = split_at(read("member_dml.sql"), "-- PART B")
    steps = [
        ("members, rooms, goals, health", member_a),
        ("trainer, availability, classes, personal", read("trainer_ddl.sql")),
        ("register, member triggers, dashboard view", member_b),
        ("admin, checkout, cart, equipment, bill view", read("admin_ddl.sql")),
        ("member sample data", member_dml_a),
        ("trainer sample data", read("trainer_dml.sql")),
        ("register sample data", member_dml_b),
        ("admin sample data", read("admin_dml.sql")),
    ]
    conn = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "postgres"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", ""),
    )
    try:
        with conn.cursor() as cur:
            if len(sys.argv) > 1 and sys.argv[1] == "reset":
                cur.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
                print("Wiped the public schema.")
            for label, sql in steps:
                cur.execute(sql)
                print("ok  " + label)
        conn.commit()
        print("Database is ready.")
    except psycopg2.Error as e:
        conn.rollback()
        print("Failed: %s" % str(e).strip())
        print("Nothing was changed. If the tables already exist, run:  python setup_db.py reset")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
