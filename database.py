# Връзка с базата данни SQLite (файлът techtrix.db).
# get_db() отваря базата, а init_db() създава всички таблици от schema.sql.

import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "techtrix.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


def get_db():
    """Отваря връзка с базата. row_factory ни позволява да пишем row["name"] вместо row[1]."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Изтрива старата база (ако има) и създава всички таблици наново от schema.sql."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = get_db()
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        sql = f.read()
    conn.executescript(sql)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()