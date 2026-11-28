-- Структурата на базата данни: всички таблици и колоните в тях.
-- init_db() в database.py изпълнява този файл, за да създаде празна база.

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('director', 'warehouse', 'production'))
);
CREATE TABLE components (
    id INTEGER PRIMARY KEY,
    part_number TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    type TEXT,
    value TEXT,
    quantity INTEGER  NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    min_quantity INTEGER CHECK (min_quantity >= 0),
    price REAL CHECK (price >= 0),
    supplier TEXT,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    sale_price REAL CHECK(sale_price >= 0),
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE bom_items (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    component_id INTEGER NOT NULL REFERENCES components(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    UNIQUE (product_id, component_id)
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    product_id INTEGER REFERENCES products(id) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity  > 0),
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'new' CHECK(status IN('new','in_production','done','cancelled')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE stock_movements (
    id INTEGER PRIMARY KEY,
    component_id INTEGER REFERENCES components(id) NOT NULL, 
    change INTEGER NOT NULL,
    unit_price REAL CHECK (unit_price >= 0),
    reason TEXT NOT NULL CHECK(reason IN ('delivery', 'production', 'correction')),
    order_id INTEGER REFERENCES orders(id),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value REAL NOT NULL
);
CREATE TABLE processes (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    hourly_rate REAL NOT NULL CHECK (hourly_rate >= 0)
);
CREATE TABLE product_processes (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    process_id INTEGER NOT NULL REFERENCES processes(id),
    hours REAL NOT NULL CHECK (hours > 0),
    UNIQUE (product_id, process_id)
);
CREATE TABLE sales (
    id INTEGER PRIMARY KEY,
    customer TEXT NOT NULL,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'shipped', 'cancelled')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);  
CREATE TABLE product_movements  (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    change INTEGER NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN('production', 'shipment', 'correction')),
    order_id INTEGER REFERENCES orders(id),
    sale_id INTEGER REFERENCES sales(id),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE login_log (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL,
    success INTEGER NOT NULL,
    login_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_seen TEXT DEFAULT CURRENT_TIMESTAMP,
    logout_at TEXT
);