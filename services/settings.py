# Настройките на фирмата, които директорът може да сменя:
# името на фирмата и месечната цел за продажби. Пазят се в таблицата settings.

DEFAULT_COMPANY_NAME = "Techtrix ERP"


def get_company_name(conn):
    """Връща името на фирмата от настройките (или стандартното, ако още не е сменяно)."""
    row = conn.execute("SELECT value FROM settings WHERE key = 'company_name'").fetchone()
    if row is None:
        return DEFAULT_COMPANY_NAME
    return row["value"]


def set_company_name(conn, name):
    """Записва новото име на фирмата. Връща записаното име."""
    name = name.strip()
    if name == "":
        raise ValueError("Името на фирмата не може да е празно")
    if len(name) > 40:
        raise ValueError("Името на фирмата може да е най-много 40 знака")
    if not any(ch.isalpha() for ch in name):
        raise ValueError("Името на фирмата трябва да съдържа поне една буква")
    with conn:
        conn.execute(
            """INSERT INTO settings (key, value) VALUES ('company_name', ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (name,),
        )
    return name

def get_sales_target(conn):
    """Връща месечната цел за продажби в евро (или None, ако още не е зададена)."""
    row = conn.execute("SELECT value FROM settings WHERE key = 'monthly_sales_target'").fetchone()
    if row is None:
        return None
    return row["value"]


def set_sales_target(conn, text):
    """Записва месечната цел за продажби. Приема и запетая: 5000,50"""
    try:
        target = float(text.replace(",", ".").replace(" ", ""))
    except ValueError:
        raise ValueError("Целта трябва да е число, например 5000")
    if target <= 0:
        raise ValueError("Целта трябва да е по-голяма от 0")
    with conn:
        conn.execute(
            """INSERT INTO settings (key, value) VALUES ('monthly_sales_target', ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (target,),
        )
    return target