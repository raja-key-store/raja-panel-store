import os
import sqlite3

db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# deposits টেবিল না থাকলে বানানো বা কলাম নিশ্চিত করা
cur.execute("""
CREATE TABLE IF NOT EXISTS deposits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    order_id TEXT UNIQUE,
    amount REAL DEFAULT 0,
    utr TEXT DEFAULT '',
    status TEXT DEFAULT 'PENDING',
    created_at INTEGER DEFAULT 0
)
""")
existing_cols = [r[1] for r in cur.execute("PRAGMA table_info(deposits)").fetchall()]
for col_name, col_def in [
    ("username", "TEXT"),
    ("order_id", "TEXT"),
    ("amount", "REAL DEFAULT 0"),
    ("utr", "TEXT DEFAULT ''"),
    ("status", "TEXT DEFAULT 'PENDING'"),
    ("created_at", "INTEGER DEFAULT 0"),
]:
    if col_name not in existing_cols:
        cur.execute(f"ALTER TABLE deposits ADD COLUMN {col_name} {col_def}")

conn.commit()
conn.close()

with open("app.py", "r", encoding="utf-8") as f:
    src = f.read()

start_tag = "# === RAJA DYNAMIC FAMGATEWAY QR ROUTES ==="
end_tag = "# === DIRECT FAMGATEWAY HELPER FUNCTIONS ==="

new_routes = """# === RAJA DYNAMIC FAMGATEWAY QR ROUTES ===
from flask import jsonify, request, session as _fg_session

def _fg_db_connect():
    _p = _fg_os.path.join(_fg_os.path.dirname(_fg_os.path.abspath(__file__)), "store.db")
    _c = sqlite3.connect(_p, timeout=15)
    _c.execute('''
        CREATE TABLE IF NOT EXISTS deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            order_id TEXT UNIQUE,
            amount REAL DEFAULT 0,
            utr TEXT DEFAULT '',
            status TEXT DEFAULT 'PENDING',
            created_at INTEGER DEFAULT 0
        )
    ''')
    return _c

def _fg_credit_user_balance(uname, amt):
    target_user = (uname or "RajaHalder1").strip()
    conn = _fg_db_connect()
    cur = conn.cursor()
    cur.execute("UPDATE users SET balance = COALESCE(balance, 0) + ? WHERE username = ?", (float(amt), target_user))
    if cur.rowcount == 0:
        cur.execute("UPDATE users SET balance = COALESCE(balance, 0) + ? WHERE id = 1", (float(amt),))
    conn.commit()
    conn.close()

@app.route("/api/raja/create-deposit", methods=["POST"])
def raja_create_deposit():
    data = request.get_json(silent=True) or request.form or {}
    try:
        amount = float(data.get("amount", 1))
    except (TypeError, ValueError):
        amount = 1.0
    if amount <= 0:
        return jsonify({"ok": False, "error": "Invalid amount"}), 400

    username = _fg_session.get("username") or data.get("username") or "RajaHalder1"
    try:
        gw_resp = create_famgateway_order(amount=amount, customer_name=username)
    except Exception as exc:
        return jsonify({"ok": False, "error": f"FamGateway create-order failed: {exc}"}), 502

    order_id = str(
        gw_resp.get("order_id")
        or gw_resp.get("id")
        or gw_resp.get("txn_id")
        or ""
    ).strip()
    if not order_id:
        return jsonify({"ok": False, "error": "No order_id returned by FamGateway"}), 502

    qr_url = str(gw_resp.get("qr_url") or gw_resp.get("qr") or gw_resp.get("qr_image") or "").strip()
    upi_intent = str(
        gw_resp.get("upi_intent")
        or gw_resp.get("upi_url")
        or gw_resp.get("intent")
        or ""
    ).strip()
    upi_id = str(gw_resp.get("upi_id") or _fg_get_env("UPI_ID", "raja2580@fam")).strip()
    gw_amount = gw_resp.get("payable_amount") or gw_resp.get("amount") or amount
    try:
        gw_amount_float = float(gw_amount)
    except (TypeError, ValueError):
        gw_amount_float = amount

    conn = _fg_db_connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO deposits (username, order_id, amount, utr, status, created_at) VALUES (?, ?, ?, '', 'PENDING', ?)",
        (username, order_id, gw_amount_float, int(__import__("time").time())),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "order_id": order_id,
        "amount": gw_amount_float,
        "qr_url": qr_url,
        "upi_intent": upi_intent,
        "upi_id": upi_id,
        "raw": gw_resp,
    })

@app.route("/api/raja/check-deposit", methods=["GET", "POST"])
def raja_check_deposit():
    data = request.get_json(silent=True) or request.args or {}
    order_id = str(data.get("order_id", "")).strip()
    if not order_id:
        return jsonify({"ok": False, "status": "error", "error": "Missing order_id"}), 400

    try:
        info = check_famgateway_order_status(order_id)
    except Exception as exc:
        return jsonify({"ok": False, "status": "pending", "error": str(exc)})

    st = str(
        info.get("status")
        or info.get("payment_status")
        or info.get("txn_status")
        or "pending"
    ).strip().lower()

    is_paid = bool(info.get("is_paid")) or st in ("paid", "success", "completed", "captured", "verified")
    is_expired = st in ("expired", "timeout", "cancelled", "failed")

    if is_paid:
        conn = _fg_db_connect()
        cur = conn.cursor()
        cur.execute("SELECT username, amount, status FROM deposits WHERE order_id = ?", (order_id,))
        row = cur.fetchone()
        credited_now = False
        utr = str(info.get("utr") or info.get("bank_utr") or info.get("rrn") or info.get("txn_id") or "").strip()

        if row:
            uname = row[0] or _fg_session.get("username") or "RajaHalder1"
            amt = float(row[1] or 0)
            cur_status = str(row[2] or "").upper()
            if cur_status != "PAID" and amt > 0:
                cur.execute(
                    "UPDATE deposits SET status = 'PAID', utr = ? WHERE order_id = ?",
                    (utr, order_id),
                )
                conn.commit()
                _fg_credit_user_balance(uname, amt)
                credited_now = True
        else:
            uname = _fg_session.get("username") or "RajaHalder1"
            amt_raw = info.get("payable_amount") or info.get("amount") or 0
            try:
                amt = float(amt_raw)
            except (TypeError, ValueError):
                amt = 0.0
            cur.execute(
                "INSERT OR IGNORE INTO deposits (username, order_id, amount, utr, status, created_at) VALUES (?, ?, ?, ?, 'PAID', ?)",
                (uname, order_id, amt, utr, int(__import__("time").time())),
            )
            conn.commit()
            if amt > 0:
                _fg_credit_user_balance(uname, amt)
                credited_now = True
        conn.close()

        return jsonify({
            "ok": True,
            "status": "paid",
            "credited": credited_now,
            "utr": utr,
            "order_id": order_id,
        })

    if is_expired:
        conn = _fg_db_connect()
        cur = conn.cursor()
        cur.execute("UPDATE deposits SET status = 'EXPIRED' WHERE order_id = ? AND status != 'PAID'", (order_id,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "status": "expired", "order_id": order_id})

    return jsonify({"ok": True, "status": st or "pending", "order_id": order_id})

"""

if start_tag in src and end_tag in src:
    s = src.find(start_tag)
    e = src.find(end_tag, s)
    src = src[:s] + new_routes + src[e:]
else:
    src = src + "\n" + new_routes

with open("app.py", "w", encoding="utf-8") as f:
    f.write(src)

print("Updated deposits table and auto-credit route successfully.")
