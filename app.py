from flask import Flask, render_template, request, session, redirect, url_for, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db
from services.inventory import receive_delivery, receive_delivery_many, correct_stock, add_component, remove_component
from services.costing import calc_cost
from services.recipes import set_bom_item, import_bom
from services.production import start_production, finish_order, cancel_order
from services.forecast import forecast_component
from services.sales import ship_sale, cancel_sale
from services.products import add_product, remove_product
from services.dashboard import get_dashboard, sales_by_month
from services.users import ROLES, create_user, set_password, set_role, delete_user, bg_time
from services.settings import get_company_name, set_company_name, get_sales_target, set_sales_target


app = Flask(__name__)

app.secret_key = "techtrix-dev-key-2026"
app.add_template_filter(bg_time, "bg_time")

@app.context_processor
def inject_company_name():
    """Подава името на фирмата на ВСИЧКИ шаблони, за да го показва base.html."""
    conn = get_db()
    name = get_company_name(conn)
    conn.close()
    return {"company_name": name}
def require_role(*roles):
    if "username" not in session:
        return redirect(url_for("login"))
    if roles and session["role"] not in roles:
        return "Нямате достъп до тази страница", 403
    return None

@app.route("/")
def index():
    if "username" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    d = get_dashboard(conn)
    p1 = request.args.get("p1", "12")           # период за графиката с общите продажби
    p2 = request.args.get("p2", "12")           # период за графиката по продукти
    product = request.args.get("product", "")   # "" = всички продукти
    chart1 = sales_by_month(conn, p1)
    chart2 = sales_by_month(conn, p2, product)
    products = conn.execute("SELECT code FROM products WHERE active = 1 ORDER BY code").fetchall()
    conn.close()
    return render_template("index.html", d=d, p1=p1, p2=p2, product=product,
                           chart1=chart1, chart2=chart2, products=products)
 
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        ok = user is not None and check_password_hash(user["password_hash"], password)
        with conn:
            cur = conn.execute(
                "INSERT INTO login_log (username, success) VALUES (?, ?)",
                (username, 1 if ok else 0)
            )
        conn.close()
        if ok:
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["log_id"] = cur.lastrowid
            return redirect(url_for("index"))
        error = "Грешно име или парола"
    return render_template("login.html", error=error)
@app.before_request
def update_last_seen():
    if "log_id" in session and request.endpoint != "static":
        conn = get_db()
        user = conn.execute(
            "SELECT role FROM users WHERE username = ?", (session["username"],)
        ).fetchone()
        if user is None:
            conn.close()
            session.clear()
            return redirect(url_for("login"))
        session["role"] = user["role"]
        with conn:
            conn.execute(
                "UPDATE login_log SET last_seen = CURRENT_TIMESTAMP WHERE id = ?",
                (session["log_id"],)
            )
        conn.close()
 
@app.route("/logout")
def logout():
    if "log_id" in session:
        conn = get_db()
        with conn:
            conn.execute(
                "UPDATE login_log SET logout_at = CURRENT_TIMESTAMP WHERE id = ?",
                (session["log_id"],)
            )
        conn.close()
    session.clear()
    return redirect(url_for("login"))
@app.route("/components", methods=["GET", "POST"])
def components():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        try:
            min_quantity = int(request.form["min_quantity"])
            add_component(conn, request.form["part_number"], request.form["name"],
                          request.form["type"], min_quantity, request.form["supplier"])
            flash(f"Компонентът „{request.form['part_number'].strip().upper()}“ е добавен", "success")
        except ValueError as e:
            flash(str(e))
        conn.close()
        return redirect(url_for("components"))
    rows = conn.execute("SELECT * FROM components WHERE active = 1 ORDER BY part_number").fetchall()
    used = conn.execute(
        """SELECT b.component_id, GROUP_CONCAT(p.code, ', ') AS codes
           FROM bom_items b JOIN products p ON p.id = b.product_id
           GROUP BY b.component_id"""
    ).fetchall()
    used_in = {u["component_id"]: u["codes"] for u in used}
    conn.close()
    return render_template("components.html", components=rows, used_in=used_in)
@app.route("/delivery", methods=["POST"])
def delivery():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    codes = request.form.getlist("part_number")
    qtys = request.form.getlist("qty")
    prices = request.form.getlist("unit_price")
    items = []
    for code, qty, price in zip(codes, qtys, prices):
        if code.strip() == "":
            continue                       # празен ред: пропускаме го
        items.append((code, int(qty), float(price)))
    conn = get_db()
    try:
        n = receive_delivery_many(conn, items)
        flash(f"Доставката е заприходена: {n} компонента", "success")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("components"))


@app.route("/api/components/search")
def component_search():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    q = request.args.get("q", "").strip()
    if len(q) < 1:
        return jsonify([])                 # празно поле: не търсим
    conn = get_db()
    rows = conn.execute(
        """SELECT part_number, name, quantity FROM components
           WHERE active = 1 AND (part_number LIKE ? OR name LIKE ?)
           ORDER BY part_number LIKE ? DESC, part_number
           LIMIT 10""",
        (q + "%", "%" + q + "%", q + "%"),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
@app.route("/movements")
def movements():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    view = request.args.get("view", "components")
    if view not in ("components", "products"):
        view = "components"
    code = request.args.get("code", "")
    reason = request.args.get("reason", "")
    date_from = request.args.get("date_from", "")   # от дата (ГГГГ-ММ-ДД)
    date_to = request.args.get("date_to", "")       # до дата
    per_page = request.args.get("per_page", 25, type=int)
    if per_page not in (25, 50, 100):
        per_page = 25

    if view == "components":
        sql = """SELECT m.created_at, c.part_number AS code, c.name, m.change, m.unit_price, m.reason
                 FROM stock_movements m
                 JOIN components c ON c.id = m.component_id
                 WHERE 1 = 1"""
        code_column = "c.part_number"
        codes_sql = "SELECT part_number AS code FROM components ORDER BY part_number"
        reasons_sql = "SELECT DISTINCT reason FROM stock_movements ORDER BY reason"
    else:
        sql = """SELECT m.created_at, p.code, m.change, m.reason, m.order_id, m.sale_id
                 FROM product_movements m
                 JOIN products p ON p.id = m.product_id
                 WHERE 1 = 1"""
        code_column = "p.code"
        codes_sql = "SELECT code FROM products ORDER BY code"
        reasons_sql = "SELECT DISTINCT reason FROM product_movements ORDER BY reason"

    params = []
    if code:
        sql += " AND " + code_column + " = ?"
        params.append(code)
    if reason:
        sql += " AND m.reason = ?"
        params.append(reason)
    if date_from and not date_to:
        date_to = date_from                # само една дата = само този ден
    if date_to and not date_from:
        date_from = date_to
    if date_from and date_to and date_from > date_to:
        date_from, date_to = date_to, date_from   # обърнати дати: разменяме ги
    if date_from:
        sql += " AND date(m.created_at) >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND date(m.created_at) <= ?"
        params.append(date_to)

    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM (" + sql + ")", params).fetchone()[0]
    pages = max(1, (total + per_page - 1) // per_page)
    page = request.args.get("page", 1, type=int)
    page = min(max(page, 1), pages)
    offset = (page - 1) * per_page
    rows = conn.execute(sql + " ORDER BY m.id DESC LIMIT ? OFFSET ?", params + [per_page, offset]).fetchall()
    codes = conn.execute(codes_sql).fetchall()
    reasons = conn.execute(reasons_sql).fetchall()
    conn.close()
    return render_template("movements.html", view=view, rows=rows, codes=codes, reasons=reasons,
                           code=code, reason=reason, page=page, pages=pages, per_page=per_page, total=total,
                           date_from=date_from, date_to=date_to)

@app.route("/correction", methods=["GET", "POST"])
def correction():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    conn = get_db()
    error = None
    if request.method == "POST":
        component_id = int(request.form["component_id"])
        change = int(request.form["change"])
        try:
            correct_stock(conn, component_id, change)
            flash(f"Корекцията е записана: {change:+d} бр.", "success")
            conn.close()
            return redirect(url_for("components"))
        except ValueError as e:
            flash(str(e))
            conn.close()
            return redirect(url_for("components"))
    rows = conn.execute("SELECT id, part_number, name, quantity FROM components WHERE active = 1 ORDER BY part_number").fetchall()
    conn.close()
    return render_template("correction.html", components=rows, error=error)
@app.route("/change-password", methods=["GET", "POST"])
def change_password():
    denied = require_role()
    if denied:
        return denied
    error = None
    message = None
    if request.method == "POST":
        old = request.form["old_password"]
        new = request.form["new_password"]
        new2 = request.form["new_password2"]
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (session["username"],)
        ).fetchone()
        if not check_password_hash(user["password_hash"], old):
            error = "Старата парола е грешна"
        elif new != new2:
            error = "Новите пароли не съвпадат"
        elif len(new) < 6:
            error = "Новата парола трябва да е поне 6 символа"
        else:
            with conn:
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new), user["id"])
                )
            message = "Паролата е сменена"
        conn.close()
    return render_template("change_password.html", error=error, message=message)
@app.route("/products", methods=["GET", "POST"])
def products():
    denied = require_role()
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        if session["role"] != "director":
            conn.close()
            return "Нямате достъп", 403
        try:
            sale_price = float(request.form["sale_price"])
            product_id = add_product(conn, request.form["code"], request.form["name"], sale_price)
            conn.close()
            flash("Продуктът е добавен. Сега добави рецептата и часовете.", "success")
            return redirect(url_for("product_detail", product_id=product_id))
        except ValueError as e:
            flash(str(e))
            conn.close()
            return redirect(url_for("products"))
    rows = conn.execute("SELECT * FROM products WHERE active = 1 ORDER BY code").fetchall()
    open_docs = conn.execute(
        """SELECT product_id, COUNT(*) AS n FROM (
               SELECT product_id FROM orders WHERE status = 'new'
               UNION ALL
               SELECT product_id FROM sales WHERE status = 'new')
           GROUP BY product_id"""
    ).fetchall()
    open_count = {d["product_id"]: d["n"] for d in open_docs}
    conn.close()
    return render_template("products.html", products=rows, open_count=open_count)
@app.route("/products/<int:product_id>", methods=["GET", "POST"])
def product_detail(product_id):
    denied = require_role()
    if denied:
        return denied
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()  
    if product is None:
        conn.close()
        return "Няма такъв продукт", 404
    if request.method == "POST":
        if session["role"] != "director":
            conn.close()
            return "Нямате достъп", 403
        component_id = int(request.form["component_id"])
        quantity = int(request.form["quantity"])
        set_bom_item(conn, product_id, component_id, quantity)
        flash("Рецептата е обновена", "success")
        conn.close()
        return redirect(url_for("product_detail", product_id=product_id))
    bom = conn.execute("""
        SELECT c.part_number, c.name, b.quantity, c.price
        FROM bom_items b
        JOIN components c ON b.component_id = c.id
        WHERE b.product_id = ?
        ORDER BY c.part_number
    """, (product_id,)).fetchall()
    processes = conn.execute("""
        SELECT pp.process_id, pr.name, pp.hours
        FROM product_processes pp
        JOIN processes pr ON pp.process_id = pr.id
        WHERE pp.product_id = ?
    """, (product_id,)).fetchall()
    cost = None
    all_components = []
    if session["role"] == "director":
        cost = calc_cost(conn, product_id)
        all_components = conn.execute("SELECT id, part_number, name FROM components WHERE active = 1 ORDER BY part_number").fetchall()
    all_processes = conn.execute("SELECT id, name, hourly_rate FROM processes ORDER BY id").fetchall()
    conn.close()
    return render_template("product_detail.html", product=product, bom=bom, processes=processes, cost=cost,
                           all_components=all_components, all_processes=all_processes)


@app.route("/orders", methods=["GET", "POST"])
def orders():
    denied = require_role()
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        if session["role"] != "director":
            conn.close()
            return "Нямате достъп", 403
        product_id = int(request.form["product_id"])
        quantity = int(request.form["quantity"])
        due_date = request.form["due_date"] or None
        with conn:
            conn.execute(
                "INSERT INTO orders (product_id, quantity, due_date) VALUES (?, ?, ?)",
                (product_id, quantity, due_date)
            )
        flash("Поръчката за производство е създадена", "success")
        conn.close()
        return redirect(url_for("orders"))
    rows = conn.execute("""
        SELECT o.id, p.code, o.quantity, o.due_date, o.status
        FROM orders o
        JOIN products p ON o.product_id = p.id
        ORDER BY o.id DESC
    """).fetchall()
    products = conn.execute("SELECT id, code, name FROM products WHERE active = 1 ORDER BY code").fetchall()
    conn.close()
    return render_template("orders.html", orders=rows, products=products)

@app.route("/orders/<int:order_id>/start", methods=["POST"])
def order_start(order_id):
    denied = require_role("director", "production")        
    if denied:
        return denied
    conn = get_db()
    try:
        start_production(conn, order_id)
        flash(f"Поръчка №{order_id} е пусната в производство", "success")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("orders"))
@app.route("/orders/<int:order_id>/finish", methods=["POST"])
def order_finish(order_id):
    denied = require_role("director", "production")
    if denied:
        return denied
    conn = get_db()
    try:
        finish_order(conn, order_id)
        flash(f"Поръчка №{order_id} е готова, продуктите са в склада", "success")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("orders"))


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
def order_cancel(order_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        cancel_order(conn, order_id)
        flash(f"Поръчка №{order_id} е отказана", "removed")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("orders"))
@app.route("/report")
def report():
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    products = conn.execute("SELECT * FROM products WHERE active = 1 ORDER BY code").fetchall()
    rows = []
    for p in products:
        cost = calc_cost(conn, p["id"])
        profit = p["sale_price"] - cost["total"]
        percent = profit / p["sale_price"] * 100
        rows.append({"code": p["code"], "name": p["name"], "cost": cost["total"],
                     "price": p["sale_price"], "profit": profit, "percent": percent})
    conn.close()
    return render_template("report.html", rows=rows)
@app.route("/forecast")
def forecast():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    conn = get_db()
    components = conn.execute("SELECT * FROM components WHERE active = 1 ORDER BY part_number").fetchall()
    rows = []
    for c in components:
        f = forecast_component(conn, c["id"])
        if f is None:
            continue
        rows.append({"part_number": c["part_number"], "name": c["name"], "quantity": c["quantity"],
                     "per_day": f["per_day"], "days_left": f["days_left"], "order_qty": f["order_qty"]})
    conn.close()
    rows.sort(key=lambda r: r["days_left"])
    return render_template("forecast.html", rows=rows)
@app.route("/products/<int:product_id>/price", methods=["POST"])
def product_price(product_id):
    denied = require_role("director")
    if denied:
        return denied
    try:
        price = float(request.form["sale_price"])
        if price <= 0:
            raise ValueError("Цената трябва да е по-голяма от 0")
    except ValueError as e:
        flash(str(e))
        return redirect(url_for("product_detail", product_id=product_id))
    conn = get_db()
    with conn:
        conn.execute("UPDATE products SET sale_price = ? WHERE id = ?", (price, product_id))
    flash(f"Новата цена е {price:.2f} €", "success")
    conn.close()
    return redirect(url_for("product_detail", product_id=product_id))
@app.route("/products/<int:product_id>/import", methods=["POST"])
def product_import(product_id):
    denied = require_role("director")
    if denied:
        return denied
    file = request.files.get("bom_file")
    if file is None or file.filename == "":
        flash("Не е избран файл")
        return redirect(url_for("product_detail", product_id=product_id))
    try:
        text = file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        flash("Файлът трябва да е текстов (UTF-8)")
        return redirect(url_for("product_detail", product_id=product_id))
    conn = get_db()
    try:
        count, created = import_bom(conn, product_id, text)
        message = f"Рецептата е заредена. Редове в нея: {count}."
        if created:
            message += " Нови компоненти в склада (с количество 0): " + ", ".join(created)
        flash(message, "success")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("product_detail", product_id=product_id))

@app.route("/products/<int:product_id>/hours", methods=["POST"])
def product_hours(product_id):
    denied = require_role("director")
    if denied:
        return denied
    try:
        process_id = int(request.form["process_id"])
        minutes = float(request.form["minutes"])
        if minutes <= 0:
            raise ValueError("Минутите трябва да са повече от 0")
        hours = minutes / 60
    except ValueError as e:
        flash(str(e))
        return redirect(url_for("product_detail", product_id=product_id))
    conn = get_db()
    with conn:
        conn.execute(
            """INSERT INTO product_processes (product_id, process_id, hours) VALUES (?, ?, ?)
               ON CONFLICT (product_id, process_id) DO UPDATE SET hours = excluded.hours""",
            (product_id, process_id, hours),
        )
    flash("Времето за процеса е записано", "success")
    conn.close()
    return redirect(url_for("product_detail", product_id=product_id))
@app.route("/sales", methods=["GET", "POST"])
def sales():
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        if session["role"] != "director":
            conn.close()
            return "Нямате достъп", 403
        customer = request.form["customer"]
        product_id = int(request.form["product_id"])
        quantity = int(request.form["quantity"])
        with conn:
            conn.execute(
                "INSERT INTO sales (customer, product_id, quantity) VALUES (?, ?, ?)",
                (customer, product_id, quantity),
            )
        flash(f"Продажбата за „{customer}“ е създадена", "success")
        conn.close()
        return redirect(url_for("sales"))
    # --- Филтри (идват от адреса, напр. /sales?customer=...&status=new) ---
    customer = request.args.get("customer", "")
    product = request.args.get("product", "")
    status = request.args.get("status", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    if date_from and not date_to:
        date_to = date_from                       # само една дата = само този ден
    if date_to and not date_from:
        date_from = date_to
    if date_from and date_to and date_from > date_to:
        date_from, date_to = date_to, date_from   # обърнати дати: разменяме ги

    sql = """
        SELECT s.id, date(s.created_at) AS day, s.customer, p.code, s.quantity,
               p.quantity AS in_stock, s.status
        FROM sales s
        JOIN products p ON s.product_id = p.id
        WHERE 1 = 1"""
    params = []
    if customer:
        sql += " AND s.customer = ?"
        params.append(customer)
    if product:
        sql += " AND p.code = ?"
        params.append(product)
    if status:
        sql += " AND s.status = ?"
        params.append(status)
    if date_from:
        sql += " AND date(s.created_at) >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND date(s.created_at) <= ?"
        params.append(date_to)
    sql += " ORDER BY s.id DESC"
    rows = conn.execute(sql, params).fetchall()

    products = conn.execute("SELECT id, code, name, quantity FROM products WHERE active = 1 ORDER BY code").fetchall()
    customers = conn.execute("SELECT DISTINCT customer FROM sales ORDER BY customer").fetchall()
    conn.close()
    return render_template("sales.html", sales=rows, products=products, customers=customers,
                           customer=customer, product=product, status=status,
                           date_from=date_from, date_to=date_to)
@app.route("/sales/<int:sale_id>/ship", methods=["POST"])
def sale_ship(sale_id):
    denied = require_role("director", "warehouse")
    if denied:
        return denied
    conn = get_db()
    try:
        ship_sale(conn, sale_id)
        flash(f"Продажба №{sale_id} е изпратена", "success")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("sales"))


@app.route("/sales/<int:sale_id>/cancel", methods=["POST"])
def sale_cancel(sale_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        cancel_sale(conn, sale_id)
        flash(f"Продажба №{sale_id} е отказана", "removed")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("sales"))
@app.route("/components/<int:component_id>/remove", methods=["POST"])
def component_remove(component_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        remove_component(conn, component_id)
        flash("Компонентът е премахнат", "removed")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("components"))
@app.route("/products/<int:product_id>/remove", methods=["POST"])
def product_remove(product_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        remove_product(conn, product_id)
        flash("Продуктът е премахнат", "removed")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("products"))
@app.route("/processes", methods=["GET", "POST"])
def processes_page():
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        try:
            process_id = int(request.form["process_id"])
            rate = float(request.form["hourly_rate"])
            if rate <= 0:
                raise ValueError("Ставката трябва да е повече от 0")
            process = conn.execute("SELECT name FROM processes WHERE id = ?", (process_id,)).fetchone()
            if process is None:
                raise ValueError("Няма такъв процес")
            with conn:
                conn.execute("UPDATE processes SET hourly_rate = ? WHERE id = ?", (rate, process_id))
            flash(f"Ставката за „{process['name']}“ вече е {rate:.2f} €/ч", "success")
        except ValueError as e:
            flash(str(e))
        conn.close()
        return redirect(url_for("processes_page"))
    rows = conn.execute(
        """SELECT pr.id, pr.name, pr.hourly_rate, COUNT(pp.product_id) AS products
           FROM processes pr
           LEFT JOIN product_processes pp ON pp.process_id = pr.id
           GROUP BY pr.id
           ORDER BY pr.id"""
    ).fetchall()
    conn.close()
    return render_template("processes.html", processes=rows)

@app.route("/admin/users", methods=["GET", "POST"])
def admin_users():
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        try:
            create_user(conn, request.form["username"], request.form["role"],
                        request.form["password"], request.form["password2"])
            flash(f"Потребителят „{request.form['username'].strip()}“ е създаден", "success")
        except ValueError as e:
            flash(str(e))
        conn.close()
        return redirect(url_for("admin_users"))
    users = conn.execute(
        """SELECT u.id, u.username, u.role,
                  (SELECT MAX(l.login_at) FROM login_log l
                   WHERE l.username = u.username AND l.success = 1) AS last_login
           FROM users u
           ORDER BY u.role, u.username"""
    ).fetchall()
    conn.close()
    return render_template("admin_users.html", users=users, roles=ROLES)
@app.route("/admin/users/<int:user_id>/password", methods=["POST"])
def admin_user_password(user_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        name = set_password(conn, user_id, request.form["password"], request.form["password2"])
        flash(f"Паролата на „{name}“ е сменена", "success")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("admin_users"))
@app.route("/admin/users/<int:user_id>/role", methods=["POST"])
def admin_user_role(user_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        role = request.form["role"]
        name = set_role(conn, user_id, role)
        flash(f"„{name}“ вече е {ROLES[role]}", "success")
        if name == session["username"]:
            session["role"] = role
    except ValueError as e:
        flash(str(e))
    conn.close()
    if session["role"] != "director":
        return redirect(url_for("index"))
    return redirect(url_for("admin_users"))
@app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
def admin_user_delete(user_id):
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    try:
        name = delete_user(conn, user_id, session["username"])
        flash(f"Потребителят „{name}“ е изтрит", "removed")
    except ValueError as e:
        flash(str(e))
    conn.close()
    return redirect(url_for("admin_users"))
 
@app.route("/admin/activity")
def admin_activity():
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    online = conn.execute(
        """SELECT username, MAX(last_seen) AS last_seen
           FROM login_log
           WHERE success = 1 AND logout_at IS NULL
             AND last_seen >= datetime('now', '-15 minutes')
           GROUP BY username
           ORDER BY username"""
    ).fetchall()
    log = conn.execute(
        """SELECT *,
                  CASE
                    WHEN success = 0 THEN 'failed'
                    WHEN logout_at IS NOT NULL THEN 'logout'
                    WHEN last_seen >= datetime('now', '-15 minutes') THEN 'online'
                    ELSE 'expired'
                  END AS state
           FROM login_log
           ORDER BY id DESC
           LIMIT 100"""
    ).fetchall()
    conn.close()
    return render_template("admin_activity.html", online=online, log=log)
@app.route("/admin/settings", methods=["GET", "POST"])
def admin_settings():
    denied = require_role("director")
    if denied:
        return denied
    conn = get_db()
    if request.method == "POST":
        try:
            set_company_name(conn, request.form["company_name"])
            target_text = request.form["sales_target"].strip()
            if target_text != "":                       # празно поле = не пипаме целта
                set_sales_target(conn, target_text)
            flash("Настройките са запазени", "success")
        except ValueError as e:
            flash(str(e))
        conn.close()
        return redirect(url_for("admin_settings"))
    name = get_company_name(conn)
    target = get_sales_target(conn)
    conn.close()
    return render_template("admin_settings.html", name=name, target=target)
if __name__ == "__main__":
    app.run(debug=True)
