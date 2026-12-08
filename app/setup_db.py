# builds the whole database from sql/DDL.sql then sql/DML.sql
#   python setup_db.py         creates everything
#   python setup_db.py reset   wipes the tables first, then creates everything
# connection comes from DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD
import os
import sys

import psycopg2


def read(name):
    # sql files live in ../sql next to this app folder
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sql", name), encoding="utf-8") as f:
        return f.read()


def main():
    steps = [
        ("tables, triggers, views, indexes", read("DDL.sql")),
        ("sample data", read("DML.sql")),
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
