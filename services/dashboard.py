# Сметките за началната страница (таблото): стойност на склада,
# продажби за месеца, колко можем да произведем, данни за графиките.

from datetime import date
from services.costing import calc_cost

PIE_COLORS = ["#2563c9", "#16a34a", "#f59e0b", "#9333ea", "#0891b2", "#dc2626"]


def get_dashboard(conn):
    """Събира числата за началната страница в един речник (dict)."""
    d = {}

    # 1) Стойност на компонентите в склада (брой × средна цена)
    d["components_value"] = conn.execute(
        "SELECT COALESCE(SUM(quantity * price), 0) FROM components WHERE active = 1"
    ).fetchone()[0]

    # 2) Продажби този месец (изпратени, по датата на изпращане)
    month = conn.execute(
        """SELECT COUNT(*) AS n, COALESCE(SUM(s.quantity * p.sale_price), 0) AS revenue
           FROM product_movements pm
           JOIN sales s ON pm.sale_id = s.id
           JOIN products p ON s.product_id = p.id
           WHERE pm.reason = 'shipment'
             AND pm.created_at >= date('now', 'start of month')"""
    ).fetchone()
    d["month_sales"] = month["n"]
    d["month_revenue"] = month["revenue"]
    target = conn.execute("SELECT value FROM settings WHERE key = 'monthly_sales_target'").fetchone()
    d["target_percent"] = round(month["revenue"] / target[0] * 100) if target else None
    d["target"] = target[0] if target else None

    # 3) Стойност на готовите продукти в склада: по себестойност и по продажна цена
    products = conn.execute(
        "SELECT id, quantity, sale_price FROM products WHERE active = 1"
    ).fetchall()
    d["products_cost_value"] = sum(p["quantity"] * calc_cost(conn, p["id"])["total"] for p in products)
    d["products_sale_value"] = sum(p["quantity"] * (p["sale_price"] or 0) for p in products)
    d["products_count"] = sum(p["quantity"] for p in products)

    # 4) Колко броя от всеки продукт можем да произведем с наличните части
    d["can_make"] = conn.execute(
        """SELECT p.code, MIN(c.quantity / b.quantity) AS n
           FROM bom_items b
           JOIN components c ON b.component_id = c.id
           JOIN products p ON b.product_id = p.id
           WHERE p.active = 1
           GROUP BY p.id
           ORDER BY p.code"""
    ).fetchall()

    # 5) Най-продавани продукти този месец: дялове за кръговата графика
    top = conn.execute(
        """SELECT p.code, SUM(-pm.change) AS sold
           FROM product_movements pm JOIN products p ON pm.product_id = p.id
           WHERE pm.reason = 'shipment'
             AND pm.created_at >= date('now', 'start of month')
           GROUP BY p.id
           ORDER BY sold DESC"""
    ).fetchall()
    total_sold = sum(t["sold"] for t in top)
    pie = []
    start = 0
    for i, t in enumerate(top):
        percent = t["sold"] / total_sold * 100
        pie.append({
            "code": t["code"],
            "sold": t["sold"],
            "percent": round(percent),
            "start": start,                      # откъде започва парчето (в %)
            "end": start + percent,              # докъде стига
            "color": PIE_COLORS[i % len(PIE_COLORS)],
        })
        start += percent
    d["pie"] = pie
    d["total_sold"] = total_sold

    return d
MONTHS_BG = ["Яну", "Фев", "Мар", "Апр", "Май", "Юни", "Юли", "Авг", "Сеп", "Окт", "Ное", "Дек"]


def month_list(period):
    """Връща месеците ('2026-11') за избрания период: '6', '12' или 'year'."""
    today = date.today()
    if period == "year":
        count = today.month                     # от януари до сега
    elif period == "12":
        count = 12
    else:
        count = 6
    months = []
    year, month = today.year, today.month
    for _ in range(count):                      # вървим назад месец по месец
        months.append(f"{year}-{month:02d}")
        month -= 1
        if month == 0:                          # преди януари е декември на миналата година
            month = 12
            year -= 1
    months.reverse()                            # от най-стария към най-новия
    return months


def sales_by_month(conn, period, product_code=""):
    """Продажби по месеци (бройки и евро) за периода. Ако има product_code, само за този продукт."""
    months = month_list(period)
    sql = """SELECT strftime('%Y-%m', pm.created_at) AS ym,
                    SUM(-pm.change) AS qty,
                    SUM(-pm.change * p.sale_price) AS revenue
             FROM product_movements pm JOIN products p ON pm.product_id = p.id
             WHERE pm.reason = 'shipment' AND pm.created_at >= ?"""
    params = [months[0] + "-01"]                # от 1-во число на най-стария месец
    if product_code:
        sql += " AND p.code = ?"
        params.append(product_code)
    sql += " GROUP BY ym"
    found = {r["ym"]: r for r in conn.execute(sql, params).fetchall()}

    rows = []
    for ym in months:                           # и месеците без продажби, с 0
        r = found.get(ym)
        rows.append({
            "label": MONTHS_BG[int(ym[5:]) - 1],
            "qty": r["qty"] if r else 0,
            "revenue": r["revenue"] if r else 0,
        })
    max_rev = max(r["revenue"] for r in rows) or 1   # „or 1“: да не делим на 0
    max_qty = max(r["qty"] for r in rows) or 1
    for r in rows:                              # височина на стълбчето в %, най-високото е 85 %
        r["rev_h"] = round(r["revenue"] / max_rev * 85)
        r["qty_h"] = round(r["qty"] / max_qty * 85)
    return rows