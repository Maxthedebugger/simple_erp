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
# --- Режийни разходи ---
# Директорът въвежда разходите за миналата година.
# От тях смятаме процента режийни: режийни / преки разходи × 100.
# Всяко поле е двойка (ключ в таблицата settings, име на български).
DIRECT_FIELDS = [
    ("cost_components", "Компоненти"),
    ("cost_salaries", "Заплати в производството"),
]
OVERHEAD_FIELDS = [
    ("cost_electricity", "Ток"),
    ("cost_water", "Вода"),
    ("cost_rent", "Наем"),
    ("cost_other", "Други режийни"),
]


def get_overhead_info(conn):
    """Връща въведените суми, общо преки, общо режийни и процента режийни."""
    amounts = {}
    for key, label in DIRECT_FIELDS + OVERHEAD_FIELDS:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        amounts[key] = row["value"] if row else None   # None = още не е въведено
    direct = sum(amounts[key] or 0 for key, label in DIRECT_FIELDS)
    overhead = sum(amounts[key] or 0 for key, label in OVERHEAD_FIELDS)
    row = conn.execute("SELECT value FROM settings WHERE key = 'overhead_percent'").fetchone()
    percent = row["value"] if row else 0
    return {"amounts": amounts, "direct": direct, "overhead": overhead, "percent": percent}


def set_overhead_costs(conn, form):
    """Записва сумите от формата и смята наново процента режийни.
    Ако всички полета са празни, не пипаме нищо и връщаме None.
    """
    fields = DIRECT_FIELDS + OVERHEAD_FIELDS
    texts = {key: form.get(key, "").strip() for key, label in fields}
    if all(text == "" for text in texts.values()):
        return None                                   # нищо не е въведено
    numbers = {}
    for key, label in fields:
        text = texts[key].replace(",", ".").replace(" ", "")
        if text == "":
            numbers[key] = 0.0                        # празно поле = 0 €
            continue
        try:
            numbers[key] = float(text)
        except ValueError:
            raise ValueError(f"„{label}“ трябва да е число, например 12000")
        if numbers[key] < 0:
            raise ValueError(f"„{label}“ не може да е отрицателно число")
    direct = sum(numbers[key] for key, label in DIRECT_FIELDS)
    overhead = sum(numbers[key] for key, label in OVERHEAD_FIELDS)
    if direct == 0:
        raise ValueError("Преките разходи трябва да са повече от 0, иначе не можем да сметнем процента")
    percent = round(overhead / direct * 100, 2)       # например 19950 / 133000 × 100 = 15.0
    with conn:
        for key, label in fields:
            conn.execute(
                """INSERT INTO settings (key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (key, numbers[key]),
            )
        conn.execute(
            """INSERT INTO settings (key, value) VALUES ('overhead_percent', ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (percent,),
        )
    return percent