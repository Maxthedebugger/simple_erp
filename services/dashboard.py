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