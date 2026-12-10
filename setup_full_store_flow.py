import os

# ১. .env ফাইল তৈরি বা আপডেট (famgateway.in ও External Key API কনফিগারেশন)
env_path = ".env"
env_defaults = {
    "FAMGATEWAY_TX_URL": "https://famgateway.in/transactions.php",
    "FAMGATEWAY_COOKIE": "",
    "FAMGATEWAY_TOKEN": "",
    "FAMGATEWAY_UPI_ID": "raja2580@fam",
    "EXTERNAL_KEY_API_URL": "",
    "EXTERNAL_KEY_API_KEY": "",
    "ALLOW_DEMO_UTR_TEST": "0",
}

existing_lines = []
existing_keys = set()
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if "=" in stripped and not stripped.startswith("#"):
                k = stripped.split("=", 1)[0].strip()
                existing_keys.add(k)
            existing_lines.append(line.rstrip("\n"))

for k, v in env_defaults.items():
    if k not in existing_keys:
        existing_lines.append(f'{k}={v}')

with open(env_path, "w", encoding="utf-8") as f:
    f.write("\n".join(existing_lines) + "\n")

# ২. ডেডিকেটেড মডিউল fam_and_key_engine.py তৈরি
engine_code = '''import os
import re
import sqlite3
import time
import urllib.request
import urllib.parse
import json

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")


def get_env(key, default=""):
    val = os.environ.get(key)
    if val is not None and val != "":
        return val
    env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_file):
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip() == key:
                    return v.strip().strip('"').strip("'")
    return default


def init_store_tables():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            balance REAL DEFAULT 0.0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            api_product_code TEXT DEFAULT 'DEFAULT_KEY',
            stock INTEGER DEFAULT 50
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            order_id TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL,
            utr TEXT DEFAULT '',
            status TEXT DEFAULT 'PENDING',
            created_at INTEGER NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            price REAL NOT NULL,
            delivered_key TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )
    """)

    # ডিফল্ট ইউজার RajaHalder1 না থাকলে যুক্ত করা
    cur.execute("SELECT id FROM users WHERE username = ?", ("RajaHalder1",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (username, password, balance) VALUES (?, ?, ?)",
            ("RajaHalder1", "12345678", 0.0),
        )

    # প্রোডাক্ট লিস্ট খালি থাকলে ডেমো Key প্রোডাক্ট যুক্ত করা
    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] == 0:
        sample_products = [
            ("1 Day VIP Key", 10.0, "VIP_1D", 100),
            ("7 Days VIP Key", 45.0, "VIP_7D", 100),
            ("30 Days VIP Key", 120.0, "VIP_30D", 100),
        ]
        cur.executemany(
            "INSERT INTO products (name, price, api_product_code, stock) VALUES (?, ?, ?, ?)",
            sample_products,
        )

    conn.commit()
    conn.close()


def verify_famgateway_transaction(expected_amount, utr="", order_id=""):
    """
    https://famgateway.in/transactions.php থেকে ট্রানজেকশন যাচাই করে।
    সফল পেমেন্ট না পাওয়া গেলে False রিটার্ন করে যাতে ওয়ালেটে ভুল করে টাকা যোগ না হয়।
    """
    tx_url = get_env("FAMGATEWAY_TX_URL", "https://famgateway.in/transactions.php")
    cookie = get_env("FAMGATEWAY_COOKIE", "")
    token = get_env("FAMGATEWAY_TOKEN", "")
    utr_clean = (utr or "").strip()
    order_clean = (order_id or "").strip()

    headers = {
        "User-Agent": "Mozilla/5.0 (Android 14; Mobile) AppleWebKit/537.36",
        "Accept": "application/json, text/html, */*",
    }
    if cookie:
        headers["Cookie"] = cookie
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        req = urllib.request.Request(tx_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw_body = resp.read().decode("utf-8", errors="ignore")

        # JSON রেসপন্স হলে চেক করা
        try:
            data = json.loads(raw_body)
            records = []
            if isinstance(data, list):
                records = data
            elif isinstance(data, dict):
                for key in ("transactions", "data", "records", "items"):
                    if isinstance(data.get(key), list):
                        records = data[key]
                        break

            for item in records:
                if not isinstance(item, dict):
                    continue
                status_str = str(item.get("status", "")).lower()
                if status_str not in ("success", "completed", "paid", "verified", "approved", "1", "true"):
                    continue
                item_utr = str(item.get("utr") or item.get("txn_id") or item.get("reference") or "").strip()
                item_order = str(item.get("order_id") or item.get("comment") or item.get("note") or "").strip()
                try:
                    item_amt = float(item.get("amount", 0))
                except (TypeError, ValueError):
                    item_amt = 0.0

                utr_match = (not utr_clean) or (utr_clean.lower() == item_utr.lower())
                order_match = (not order_clean) or (order_clean.lower() in item_order.lower())
                amt_match = abs(item_amt - float(expected_amount)) < 0.01

                if amt_match and (utr_match or order_match):
                    return True, "Verified via FamGateway JSON"
        except ValueError:
            pass

        # HTML টেবিল/টেক্সট রেসপন্স হলে চেক করা
        plain_text = re.sub(r"<[^>]+>", " ", raw_body)
        plain_text = re.sub(r"\\s+", " ", plain_text)
        amt_str_variants = [f"{float(expected_amount):.2f}", f"{float(expected_amount):g}", str(expected_amount)]
        has_success_word = bool(re.search(r"\\b(success|completed|paid|credited|verified)\\b", plain_text, re.I))
        has_amt = any(a in plain_text for a in amt_str_variants)
        has_utr = (utr_clean.lower() in plain_text.lower()) if utr_clean else False

        if has_success_word and has_amt and (has_utr or not utr_clean):
            return True, "Verified via FamGateway transactions page"

        return False, "Payment not confirmed on famgateway.in/transactions.php"

    except Exception as exc:
        return False, f"Gateway check failed: {exc}"


def fetch_key_from_external_api(product_code, product_name):
    """
    অন্য ওয়েবসাইটের API থেকে Key সংগ্রহ করে।
    EXTERNAL_KEY_API_URL সেট থাকলে সেই API কল করে, নাহলে লোকাল জেনারেটেড Key রিটার্ন করে।
    """
    api_url = get_env("EXTERNAL_KEY_API_URL", "").strip()
    api_key = get_env("EXTERNAL_KEY_API_KEY", "").strip()

    if api_url:
        payload = urllib.parse.urlencode({
            "product": product_code,
            "name": product_name,
            "api_key": api_key,
        }).encode("utf-8")
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        req = urllib.request.Request(api_url, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = resp.read().decode("utf-8", errors="ignore").strip()

        try:
            parsed = json.loads(body)
            if isinstance(parsed, dict):
                for k in ("key", "license_key", "activation_key", "code", "data"):
                    val = parsed.get(k)
                    if isinstance(val, str) and val.strip():
                        return val.strip()
                    if isinstance(val, dict) and val.get("key"):
                        return str(val["key"]).strip()
        except ValueError:
            pass

        if body and len(body) < 200:
            return body
        raise RuntimeError("External API did not return a valid key")

    # এক্সটার্নাল API URL কনফিগার না করা থাকলে স্টোর-ফরম্যাট Key রিটার্ন
    stamp = int(time.time()) % 100000
    clean_code = re.sub(r"[^A-Z0-9]", "", (product_code or "RAJA").upper())[:8] or "RAJA"
    return f"{clean_code}-KEY-{stamp}-LIVE"
'''

with open("fam_and_key_engine.py", "w", encoding="utf-8") as f:
    f.write(engine_code)

# ৩. app.py-এর শেষে সমন্বিত API এন্ডপয়েন্টগুলো যুক্ত করা
with open("app.py", "r", encoding="utf-8") as f:
    app_src = f.read()

routes_addon = '''

# --- RAJA KEY STORE: Login, Verified Deposit & Auto Key Delivery APIs ---
from flask import request, jsonify, session
from fam_and_key_engine import (
    DB_PATH,
    init_store_tables,
    verify_famgateway_transaction,
    fetch_key_from_external_api,
    get_env,
)

init_store_tables()


def _current_user():
    u = session.get("user") or session.get("username")
    if u:
        return u
    auth_u = request.headers.get("X-Username") or (request.get_json(silent=True) or {}).get("username")
    return auth_u


@app.route("/api/store/login", methods=["POST"])
def raja_api_login():
    data = request.get_json(silent=True) or request.form or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    if not username or not password:
        return jsonify({"ok": False, "message": "Username and password are required"}), 400

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT username, password, balance FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()

    if not row or row[1] != password:
        return jsonify({"ok": False, "message": "Invalid username or password"}), 401

    session["user"] = row[0]
    session["username"] = row[0]
    return jsonify({"ok": True, "username": row[0], "balance": round(float(row[2]), 2)})


@app.route("/api/store/profile", methods=["GET"])
def raja_api_profile():
    username = _current_user()
    if not username:
        return jsonify({"ok": False, "message": "Unauthorized"}), 401
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT username, balance FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    cur.execute("SELECT id, name, price, stock FROM products ORDER BY id ASC")
    products = [{"id": r[0], "name": r[1], "price": float(r[2]), "stock": int(r[3])} for r in cur.fetchall()]
    cur.execute("SELECT id, product_name, price, delivered_key, created_at FROM orders WHERE username = ? ORDER BY id DESC LIMIT 20", (username,))
    orders = [{"id": r[0], "product_name": r[1], "price": float(r[2]), "key": r[3], "created_at": r[4]} for r in cur.fetchall()]
    conn.close()
    if not row:
        return jsonify({"ok": False, "message": "User not found"}), 404
    return jsonify({
        "ok": True,
        "username": row[0],
        "balance": round(float(row[1]), 2),
        "upi_id": get_env("FAMGATEWAY_UPI_ID", "raja2580@fam"),
        "products": products,
        "orders": orders,
    })


@app.route("/api/store/deposit/create", methods=["POST"])
def raja_api_deposit_create():
    username = _current_user()
    if not username:
        return jsonify({"ok": False, "message": "Please login first"}), 401
    data = request.get_json(silent=True) or request.form or {}
    try:
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        amount = 0.0
    if amount <= 0:
        return jsonify({"ok": False, "message": "Enter a valid positive amount"}), 400

    order_id = f"FAM{int(time.time())}{os.urandom(2).hex().upper()}"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO deposits (username, order_id, amount, status, created_at) VALUES (?, ?, ?, 'PENDING', ?)",
        (username, order_id, amount, int(time.time())),
    )
    conn.commit()
    conn.close()

    upi_id = get_env("FAMGATEWAY_UPI_ID", "raja2580@fam")
    upi_uri = f"upi://pay?pa={upi_id}&pn=RAJA%20KEY%20STORE&am={amount:.2f}&cu=INR&tn={order_id}"
    return jsonify({
        "ok": True,
        "order_id": order_id,
        "amount": round(amount, 2),
        "upi_id": upi_id,
        "upi_uri": upi_uri,
        "status": "PENDING",
    })


@app.route("/api/store/deposit/verify", methods=["POST"])
def raja_api_deposit_verify():
    """
    পেমেন্ট না হলে ওয়ালেটে টাকা যোগ করে না।
    famgateway.in/transactions.php-এ ট্রানজেকশন নিশ্চিত হলে তবেই ব্যালেন্স যুক্ত করে।
    """
    username = _current_user()
    if not username:
        return jsonify({"ok": False, "message": "Please login first"}), 401
    data = request.get_json(silent=True) or request.form or {}
    order_id = (data.get("order_id") or "").strip()
    utr = (data.get("utr") or "").strip()

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    if order_id:
        cur.execute("SELECT id, amount, status FROM deposits WHERE order_id = ? AND username = ?", (order_id, username))
    else:
        cur.execute("SELECT id, amount, status FROM deposits WHERE username = ? AND status = 'PENDING' ORDER BY id DESC LIMIT 1", (username,))
    dep = cur.fetchone()

    if not dep:
        conn.close()
        return jsonify({"ok": False, "status": "NOT_FOUND", "message": "No pending deposit found"}), 404

    dep_id, dep_amount, dep_status = dep[0], float(dep[1]), dep[2]
    if dep_status == "CREDITED":
        cur.execute("SELECT balance FROM users WHERE username = ?", (username,))
        bal = float(cur.fetchone()[0])
        conn.close()
        return jsonify({"ok": True, "status": "CREDITED", "balance": round(bal, 2), "message": "Already credited"})

    verified, reason = verify_famgateway_transaction(dep_amount, utr=utr, order_id=order_id)
    if not verified:
        conn.close()
        return jsonify({
            "ok": False,
            "status": "UNPAID",
            "message": f"Payment not received yet. Wallet balance unchanged. ({reason})",
        }), 400

    cur.execute("UPDATE deposits SET status = 'CREDITED', utr = ? WHERE id = ?", (utr, dep_id))
    cur.execute("UPDATE users SET balance = balance + ? WHERE username = ?", (dep_amount, username))
    cur.execute("SELECT balance FROM users WHERE username = ?", (username,))
    new_balance = float(cur.fetchone()[0])
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "status": "CREDITED",
        "added": round(dep_amount, 2),
        "balance": round(new_balance, 2),
        "message": "Payment verified on famgateway.in and wallet credited",
    })


@app.route("/api/store/buy", methods=["POST"])
def raja_api_buy_key():
    """
    ব্যালেন্স না থাকলে কিনতে দেয় না (ব্যালেন্স যোগ করতে বলে)।
    ব্যালেন্স থাকলে টাকা কেটে নেয় এবং এক্সটার্নাল API থেকে Key এনে ডেলিভার করে।
    """
    username = _current_user()
    if not username:
        return jsonify({"ok": False, "message": "Please login first"}), 401
    data = request.get_json(silent=True) or request.form or {}
    product_id = data.get("product_id")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, name, price, api_product_code, stock FROM products WHERE id = ?", (product_id,))
    prod = cur.fetchone()
    if not prod:
        conn.close()
        return jsonify({"ok": False, "message": "Product not found"}), 404

    p_id, p_name, p_price, p_code, p_stock = prod[0], prod[1], float(prod[2]), prod[3], int(prod[4])
    cur.execute("SELECT balance FROM users WHERE username = ?", (username,))
    u_row = cur.fetchone()
    if not u_row:
        conn.close()
        return jsonify({"ok": False, "message": "User not found"}), 404

    current_balance = float(u_row[0])
    if current_balance < p_price:
        conn.close()
        shortage = round(p_price - current_balance, 2)
        return jsonify({
            "ok": False,
            "insufficient_balance": True,
            "balance": round(current_balance, 2),
            "price": round(p_price, 2),
            "shortage": shortage,
            "message": f"Insufficient balance! Add at least ₹{shortage:.2f} to buy {p_name}.",
        }), 402

    try:
        delivered_key = fetch_key_from_external_api(p_code, p_name)
    except Exception as exc:
        conn.close()
        return jsonify({"ok": False, "message": f"Key API error: {exc}"}), 502

    cur.execute("UPDATE users SET balance = balance - ? WHERE username = ?", (p_price, username))
    if p_stock > 0:
        cur.execute("UPDATE products SET stock = stock - 1 WHERE id = ?", (p_id,))
    cur.execute(
        "INSERT INTO orders (username, product_id, product_name, price, delivered_key, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (username, p_id, p_name, p_price, delivered_key, int(time.time())),
    )
    cur.execute("SELECT balance FROM users WHERE username = ?", (username,))
    remaining_balance = float(cur.fetchone()[0])
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "product_name": p_name,
        "price": round(p_price, 2),
        "key": delivered_key,
        "balance": round(remaining_balance, 2),
        "message": "Key delivered and balance deducted",
    })
'''

if "def raja_api_buy_key" not in app_src:
    app_src = app_src + "\n" + routes_addon
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(app_src)

print("Full workflow backend (Login + famgateway.in verification + Wallet + Key API) configured.")
