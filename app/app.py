"""Store Orders Dashboard - Version 2

A small Flask app to manage grocery orders (fake data only).
Orders are saved in a SQLite file, so they stay after a restart.
"""
import os
import sqlite3
import threading

from flask import Flask, jsonify, redirect, render_template, request, url_for

VERSION = os.getenv("APP_VERSION", "v1")
ENABLE_BREAK = os.getenv("ENABLE_BREAK", "false") == "true"
DATA_DIR = os.getenv("DATA_DIR", "data")
DB_FILE = os.path.join(DATA_DIR, "orders.db")

STATUSES = ["Pending", "Packed", "Out for delivery", "Delivered"]

app = Flask(__name__)
memory_hog = []  # used only by /break/memory


def get_db():
    db = sqlite3.connect(DB_FILE)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    """Create the table and add a few sample orders the first time."""
    os.makedirs(DATA_DIR, exist_ok=True)
    db = get_db()
    db.execute(
        """CREATE TABLE IF NOT EXISTS orders (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               customer TEXT NOT NULL,
               items INTEGER NOT NULL,
               total REAL NOT NULL,
               status TEXT NOT NULL DEFAULT 'Pending')"""
    )
    if db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        samples = [
            ("Customer A", 5, 1250.00, "Delivered"),
            ("Customer B", 2, 480.50, "Packed"),
            ("Customer C", 9, 3120.00, "Pending"),
            ("Customer D", 4, 890.75, "Out for delivery"),
        ]
        db.executemany(
            "INSERT INTO orders (customer, items, total, status) VALUES (?, ?, ?, ?)",
            samples,
        )
        db.commit()
    db.close()


init_db()


@app.route("/")
def index():
    search = request.args.get("q", "").strip()
    db = get_db()
    if search:
        orders = db.execute(
            "SELECT * FROM orders WHERE customer LIKE ? ORDER BY id DESC",
            ("%" + search + "%",),
        ).fetchall()
    else:
        orders = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    db.close()
    summary = {s: sum(1 for o in orders if o["status"] == s) for s in STATUSES}
    revenue = sum(o["total"] for o in orders)
    return render_template(
        "index.html",
        orders=orders,
        summary=summary,
        revenue=revenue,
        version=VERSION,
        break_enabled=ENABLE_BREAK,
        search=search,
    )


@app.route("/add", methods=["POST"])
def add_order():
    customer = request.form.get("customer", "").strip()
    try:
        items = int(request.form.get("items", 0))
        total = float(request.form.get("total", 0))
    except ValueError:
        return "Items and total must be numbers", 400
    if not customer or items < 1 or total <= 0:
        return "Please fill all fields correctly", 400

    db = get_db()
    db.execute(
        "INSERT INTO orders (customer, items, total) VALUES (?, ?, ?)",
        (customer, items, total),
    )
    db.commit()
    db.close()
    app.logger.info("Order added for %s", customer)
    return redirect(url_for("index"))


@app.route("/next/<int:order_id>", methods=["POST"])
def next_status(order_id):
    """Move an order to the next status (Pending -> Packed -> ...)."""
    db = get_db()
    row = db.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        db.close()
        return "Order not found", 404
    pos = STATUSES.index(row["status"])
    if pos < len(STATUSES) - 1:
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (STATUSES[pos + 1], order_id))
        db.commit()
    db.close()
    return redirect(url_for("index"))


@app.route("/delete/<int:order_id>", methods=["POST"])
def delete_order(order_id):
    db = get_db()
    db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    db.commit()
    db.close()
    return redirect(url_for("index"))


@app.route("/api/orders")
def api_orders():
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT * FROM orders ORDER BY id")]
    db.close()
    return jsonify(rows)


@app.route("/health")
def health():
    """Used by Docker, Jenkins and the health-check script."""
    try:
        db = get_db()
        db.execute("SELECT 1")
        db.close()
    except Exception as err:
        app.logger.error("Health check failed: %s", err)
        return jsonify(status="error", detail=str(err)), 500
    return jsonify(status="ok", version=VERSION)


# ---------------------------------------------------------------
# Demo failure routes. They only work when ENABLE_BREAK=true.
# They are used to test monitoring and the AI incident helper.
# ---------------------------------------------------------------
def break_allowed():
    return ENABLE_BREAK


@app.route("/break/disk")
def break_disk():
    if not break_allowed():
        return "disabled", 403
    path = os.path.join(DATA_DIR, "junk_%d.bin" % len(os.listdir(DATA_DIR)))
    with open(path, "wb") as f:
        f.write(b"0" * 200 * 1024 * 1024)  # 200 MB
    app.logger.error("DISK: wrote 200 MB junk file %s", path)
    return "wrote 200 MB junk file"


@app.route("/break/memory")
def break_memory():
    if not break_allowed():
        return "disabled", 403
    memory_hog.append(bytearray(100 * 1024 * 1024))  # 100 MB
    app.logger.error("MEMORY: holding %d MB", len(memory_hog) * 100)
    return "holding %d MB" % (len(memory_hog) * 100)


@app.route("/break/crash")
def break_crash():
    if not break_allowed():
        return "disabled", 403
    app.logger.critical("CRASH: app was told to exit")
    threading.Timer(0.5, lambda: os._exit(1)).start()
    return "crashing in half a second"


@app.route("/break/clean")
def break_clean():
    if not break_allowed():
        return "disabled", 403
    memory_hog.clear()
    for name in os.listdir(DATA_DIR):
        if name.startswith("junk_"):
            os.remove(os.path.join(DATA_DIR, name))
    return "cleaned"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
