# Пълни базата с измислени (демо) данни за последните 12 месеца:
# доставки на компоненти, поръчки за производство, продажби и влизания на потребителите.
# Пуска се ВЕДНЪЖ: python seed_year.py   (второ пускане не прави нищо)
import math
import random
from datetime import datetime, timedelta, date, timezone
from database import get_db

random.seed(2026)          # винаги едни и същи „случайни“ числа
conn = get_db()

# --- Защита от двойно пускане ---
done = conn.execute("SELECT value FROM settings WHERE key = 'demo_year'").fetchone()
if done is not None:
    print("Демо данните вече са добавени. Нищо не правя.")
    conn.close()
    raise SystemExit

now = datetime.now(timezone.utc).replace(tzinfo=None)   # сега, в UTC (като базата)
products = conn.execute("SELECT id, code FROM products WHERE active = 1 ORDER BY id").fetchall()
bom = conn.execute("SELECT product_id, component_id, quantity FROM bom_items").fetchall()
users = [u["username"] for u in conn.execute("SELECT username FROM users ORDER BY id")]

customers = [
    "Агро Тех ООД", "Зелена Оранжерия ЕООД", "Смарт Склад ООД", "Енерго Мониторинг АД",
    "Телеком Сървис ООД", "Хладилна Логистика ЕООД", "Строй Контрол ООД", "Винарска изба Мелник",
    "Фарма Дистрибуция АД", "Сървър Център София", "Био Ферма Тракия", "Музей на Пловдив",
]
# Колко се продава от всеки продукт (сензорът за влажност се продава най-много, особено лятото)
popularity = {"TX-HUM1": 1.0, "TX-ETH1": 0.8, "TX-GSM1": 0.6}
summer = {5: 1.3, 6: 1.4, 7: 1.4, 8: 1.3, 12: 0.7, 1: 0.7}   # сезонност по месеци


def at(day, hour_from=6, hour_to=14):
    """Случаен час в работното време (в UTC) за даден ден."""
    t = datetime(day.year, day.month, day.day, random.randint(hour_from, hour_to), random.randint(0, 59), random.randint(0, 59))
    return min(t, now - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")


def months_back(n):
    """Първите дни на последните n месеца (включително текущия), от най-стария."""
    y, m = now.year, now.month
    result = []
    for _ in range(n):
        result.append(date(y, m, 1))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(result))


totals = {"доставки": 0, "поръчки": 0, "продажби": 0, "влизания": 0}

with conn:
    for first in months_back(12):
        last_day = (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        last_day = min(last_day, now.date() - timedelta(days=1))   # не отиваме в бъдещето
        if last_day < first + timedelta(days=9):
            continue

        # 1) Колко ще произведем този месец: от 1 до 20 броя от всеки продукт
        plan = {p["id"]: random.randint(1, 20) for p in products}

        # 2) Доставка в началото на месеца: точно колкото трябва + 10 % резерв
        need = {}
        for b in bom:
            if b["product_id"] in plan:
                need[b["component_id"]] = need.get(b["component_id"], 0) + b["quantity"] * plan[b["product_id"]]
        delivery_day = first + timedelta(days=random.randint(0, 2))
        for component_id, qty in need.items():
            qty = math.ceil(qty * 1.1)
            comp = conn.execute("SELECT quantity, price FROM components WHERE id = ?", (component_id,)).fetchone()
            unit_price = round((comp["price"] or 0.1) * random.uniform(0.95, 1.05), 2)
            new_qty = comp["quantity"] + qty
            new_price = (comp["quantity"] * (comp["price"] or 0) + qty * unit_price) / new_qty
            conn.execute("UPDATE components SET quantity = ?, price = ? WHERE id = ?", (new_qty, new_price, component_id))
            conn.execute(
                "INSERT INTO stock_movements (component_id, change, unit_price, reason, created_at) VALUES (?, ?, ?, 'delivery', ?)",
                (component_id, qty, unit_price, at(delivery_day)),
            )
            totals["доставки"] += 1

        # 3) Поръчки за производство: създадени между 3-ти и 8-ми, готови 2–5 дни по-късно
        for product_id, qty in plan.items():
            created = first + timedelta(days=random.randint(3, 8))
            finished = created + timedelta(days=random.randint(2, 5))
            cur = conn.execute(
                "INSERT INTO orders (product_id, quantity, due_date, status, created_at) VALUES (?, ?, ?, 'done', ?)",
                (product_id, qty, (created + timedelta(days=14)).isoformat(), at(created)),
            )
            order_id = cur.lastrowid
            for b in bom:
                if b["product_id"] == product_id:
                    conn.execute("UPDATE components SET quantity = quantity - ? WHERE id = ?", (b["quantity"] * qty, b["component_id"]))
                    conn.execute(
                        "INSERT INTO stock_movements (component_id, change, reason, order_id, created_at) VALUES (?, ?, 'production', ?, ?)",
                        (b["component_id"], -b["quantity"] * qty, order_id, at(finished)),
                    )
            conn.execute("UPDATE products SET quantity = quantity + ? WHERE id = ?", (qty, product_id))
            conn.execute(
                "INSERT INTO product_movements (product_id, change, reason, order_id, created_at) VALUES (?, ?, 'production', ?, ?)",
                (product_id, qty, order_id, at(finished, 13, 15)),
            )
            totals["поръчки"] += 1

        # 4) Продажби: след производството, до края на месеца, не повече от наличното
        for p in products:
            in_stock = conn.execute("SELECT quantity FROM products WHERE id = ?", (p["id"],)).fetchone()[0]
            share = popularity.get(p["code"], 0.7) * summer.get(first.month, 1.0) * random.uniform(0.6, 0.9)
            to_sell = min(in_stock, round(in_stock * min(share, 1.0)))
            while to_sell > 0:
                qty = min(to_sell, random.randint(1, 6))
                day = first + timedelta(days=random.randint(12, max(12, (last_day - first).days)))
                created = at(day)
                cur = conn.execute(
                    "INSERT INTO sales (customer, product_id, quantity, status, created_at) VALUES (?, ?, ?, 'shipped', ?)",
                    (random.choice(customers), p["id"], qty, created),
                )
                conn.execute("UPDATE products SET quantity = quantity - ? WHERE id = ?", (qty, p["id"]))
                conn.execute(
                    "INSERT INTO product_movements (product_id, change, reason, sale_id, created_at) VALUES (?, ?, 'shipment', ?, ?)",
                    (p["id"], -qty, cur.lastrowid, created),
                )
                to_sell -= qty
                totals["продажби"] += 1
            if random.random() < 0.3:      # понякога клиент се отказва
                conn.execute(
                    "INSERT INTO sales (customer, product_id, quantity, status, created_at) VALUES (?, ?, ?, 'cancelled', ?)",
                    (random.choice(customers), p["id"], random.randint(1, 5), at(first + timedelta(days=random.randint(10, 20)))),
                )

        # 5) Влизания: всеки работен ден почти всеки потребител влиза сутрин
        day = first
        while day <= last_day:
            if day.weekday() < 5:
                for username in users:
                    if random.random() < 0.85:
                        if random.random() < 0.04:   # грешна парола понякога
                            t = at(day, 6, 7)
                            conn.execute("INSERT INTO login_log (username, success, login_at, last_seen) VALUES (?, 0, ?, ?)", (username, t, t))
                        login = datetime.strptime(at(day, 6, 7), "%Y-%m-%d %H:%M:%S")
                        seen = login + timedelta(hours=random.randint(2, 8), minutes=random.randint(0, 59))
                        logout = (seen + timedelta(minutes=random.randint(1, 10))).strftime("%Y-%m-%d %H:%M:%S") if random.random() < 0.7 else None
                        conn.execute(
                            "INSERT INTO login_log (username, success, login_at, last_seen, logout_at) VALUES (?, 1, ?, ?, ?)",
                            (username, login.strftime("%Y-%m-%d %H:%M:%S"), seen.strftime("%Y-%m-%d %H:%M:%S"), logout),
                        )
                        totals["влизания"] += 1
            day += timedelta(days=1)

    conn.execute("INSERT INTO settings (key, value) VALUES ('demo_year', 1)")

conn.close()
print("Готово:", ", ".join(f"{k}: {v}" for k, v in totals.items()))