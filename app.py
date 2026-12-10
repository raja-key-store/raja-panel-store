import os, re, time, sqlite3, datetime
import os, re, time, datetime
import re, os, time, datetime
import re
import requests as http_requests
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import random
import string
import hashlib
import os
import uuid
import urllib.parse
import urllib.request
import json
from datetime import datetime, timezone

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "raja-panel-store-complete-2026")
DB_NAME = os.environ.get("DB_PATH", "store.db")

# Google OAuth 2.0 Config
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.environ.get("GOOGLE_REDIRECT_URI", "")

# FamGateway Config (https://famgateway.in/dashboard.php)
FAMGATEWAY_DASHBOARD_URL = os.environ.get("FAMGATEWAY_DASHBOARD_URL", "https://famgateway.in/dashboard.php")
FAMGATEWAY_API_KEY = os.environ.get("FAMGATEWAY_API_KEY", "")
FAMGATEWAY_MERCHANT_ID = os.environ.get("FAMGATEWAY_MERCHANT_ID", "")
FAMGATEWAY_STATUS_URL = os.environ.get("FAMGATEWAY_STATUS_URL", "https://famgateway.in/api/check-status")
FAMGATEWAY_TXNS_URL = os.environ.get("FAMGATEWAY_TXNS_URL", "https://famgateway.in/api/transactions")
DEFAULT_UPI_ID = os.environ.get("UPI_ID", "paytm.s22b2a3@pty")
DEFAULT_PAYEE_NAME = os.environ.get("PAYEE_NAME", "RAJA KEY STORE")
AUTO_SIMULATE_GATEWAY = os.environ.get("AUTO_SIMULATE_GATEWAY", "1") == "1"
ADMIN_SECRET_PIN = os.environ.get("ADMIN_PIN", "123456")

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def hash_pass(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def generate_ref_code() -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=12))

def generate_license_key() -> str:
    parts = ["".join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3)]
    return "RAJA-" + "-".join(parts)

def build_upi_intent(amount: float, order_id: str, note: str = "RAJA PANEL DEPOSIT") -> str:
    params = {
        "pa": DEFAULT_UPI_ID,
        "pn": DEFAULT_PAYEE_NAME,
        "am": f"{amount:.2f}",
        "cu": "INR",
        "tr": order_id,
        "tn": note,
    }
    return "upi://pay?" + urllib.parse.urlencode(params)

def get_google_redirect_uri() -> str:
    if GOOGLE_REDIRECT_URI:
        return GOOGLE_REDIRECT_URI
    return url_for("google_oauth_callback", _external=True)

def sync_google_user(email: str, display_name: str = "", ref_code: str = "") -> str:
    clean_email = (email or "rh468352@gmail.com").strip().lower()
    base_name = (display_name or clean_email.split("@")[0] or "RajaHalder1").strip()
    safe_username = "".join(ch for ch in base_name if ch.isalnum() or ch == "_")[:24] or "RajaHalder1"
    if clean_email == "rh468352@gmail.com":
        safe_username = "RajaHalder1"

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ? OR username = ?", (clean_email, safe_username)).fetchone()
    if not user:
        candidate = safe_username
        if conn.execute("SELECT id FROM users WHERE username = ?", (candidate,)).fetchone():
            candidate = f"{safe_username[:18]}_{uuid.uuid4().hex[:4]}"
        role_val = "Admin" if candidate == "RajaHalder1" or clean_email == "rh468352@gmail.com" else "User"
        referrer = None
        if ref_code:
            ref_owner = conn.execute("SELECT referral_code FROM users WHERE referral_code = ?", (ref_code,)).fetchone()
            if ref_owner:
                referrer = ref_owner["referral_code"]

        conn.execute("""INSERT INTO users
            (username, email, phone, password_hash, two_fa_enabled, balance, referral_bonus, referred_spend, referral_code, referred_by, role, created_at)
            VALUES (?, ?, '', ?, 0, 0.0, 0.0, 0.0, ?, ?, ?, ?)""",
            (candidate, clean_email, hash_pass(f"google-oauth:{clean_email}"), generate_ref_code(), referrer, role_val, datetime.now().isoformat())
        )
        conn.commit()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (candidate,)).fetchone()
    else:
        if safe_username == "RajaHalder1" and user["role"] == "User":
            conn.execute("UPDATE users SET role = 'Admin' WHERE id = ?", (user["id"],))
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()

    conn.close()
    return user["username"]

def init_db():
    conn = get_db()
    c = conn.cursor()
    try:
        cols = [r[1] for r in c.execute("PRAGMA table_info(products_catalog)").fetchall()]
        if "reseller_price" not in cols:
            c.execute("ALTER TABLE products_catalog ADD COLUMN reseller_price REAL")
            conn.commit()
    except Exception:
        pass
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS product_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT UNIQUE NOT NULL,
                video_url TEXT NOT NULL,
                updated_at TEXT
            )
        """)
        conn.commit()
    except Exception:
        pass



    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT DEFAULT '',
        password_hash TEXT NOT NULL,
        two_fa_enabled INTEGER DEFAULT 0,
        balance REAL DEFAULT 0.0,
        referral_bonus REAL DEFAULT 0.0,
        referred_spend REAL DEFAULT 0.0,
        referral_code TEXT UNIQUE NOT NULL,
        referred_by TEXT DEFAULT NULL,
        role TEXT DEFAULT 'User',
        created_at TEXT NOT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS payment_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT UNIQUE NOT NULL,
        username TEXT NOT NULL,
        method TEXT NOT NULL,
        amount REAL NOT NULL,
        upi_uri TEXT NOT NULL,
        auto_product TEXT DEFAULT '',
        auto_plan TEXT DEFAULT '',
        auto_price REAL DEFAULT 0.0,
        delivered_key TEXT DEFAULT '',
        status TEXT DEFAULT 'pending',
        credited INTEGER DEFAULT 0,
        gateway_ref TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        paid_at TEXT DEFAULT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS keys_stock (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        plan TEXT NOT NULL,
        price REAL NOT NULL,
        license_key TEXT UNIQUE NOT NULL,
        status TEXT DEFAULT 'available',
        owner_username TEXT DEFAULT NULL,
        resets_used INTEGER DEFAULT 0,
        purchased_at TEXT DEFAULT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        type TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        status TEXT NOT NULL,
        details TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS password_resets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT NOT NULL,
        reset_code TEXT NOT NULL,
        is_used INTEGER DEFAULT 0,
        expires_at TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS products_catalog (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        plan TEXT NOT NULL,
        price REAL NOT NULL,
        badge TEXT DEFAULT 'ONLINE • SAFE',
        features TEXT DEFAULT 'Headshot,Location,Nonroot,Simple setup',
        is_active INTEGER DEFAULT 1
    )""")

    c.execute("SELECT id FROM users WHERE username = ?", ("RajaHalder1",))
    if not c.fetchone():
        c.execute("""INSERT INTO users
            (username, email, phone, password_hash, two_fa_enabled, balance, referral_bonus, referred_spend, referral_code, referred_by, role, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ("RajaHalder1", "rh468352@gmail.com", "", hash_pass("12345678"), 0, 0.0, 0.0, 0.0, "38dc26a6f74b", None, "Admin", datetime.now().isoformat())
        )
    else:
        c.execute("UPDATE users SET role = 'Admin' WHERE username = 'RajaHalder1' AND role = 'User'")

    c.execute("SELECT COUNT(*) as cnt FROM products_catalog")
    if c.fetchone()["cnt"] == 0:
        seed_products = [
            ("PRIME HOOK NONROOT !!", "1 DAY", 50.0, "ONLINE • SAFE", "Headshot,Location,Nonroot,Simple setup", 1),
            ("PRIME HOOK NONROOT !!", "3 DAYS", 130.0, "ONLINE • SAFE", "Headshot,Location,Nonroot,Simple setup", 1),
            ("PRIME HOOK NONROOT !!", "7 DAYS", 150.0, "ONLINE • SAFE", "Headshot,Location,Nonroot,Simple setup", 1),
            ("PRIME HOOK NONROOT !!", "10 DAYS", 220.0, "ONLINE • SAFE", "Headshot,Location,Nonroot,Simple setup", 1),
            ("DRIP WIRE IOS + NONROOT!!", "6 HOURS", 30.0, "IOS + ANDROID", "Main account,Safe,Headshot,Location", 1),
            ("DRIP WIRE IOS + NONROOT!!", "12 HOURS", 60.0, "IOS + ANDROID", "Main account,Safe,Headshot,Location", 1),
            ("DRIP WIRE IOS + NONROOT!!", "1 DAY", 70.0, "IOS + ANDROID", "Main account,Safe,Headshot,Location", 1),
            ("DRIP WIRE IOS + NONROOT!!", "3 DAYS", 115.0, "IOS + ANDROID", "Main account,Safe,Headshot,Location", 1),
            ("DRIP WIRE IOS + NONROOT!!", "7 DAYS", 300.0, "IOS + ANDROID", "Main account,Safe,Headshot,Location", 1),
            ("DRIP WIRE IOS + NONROOT!!", "30 DAYS", 700.0, "IOS + ANDROID", "Main account,Safe,Headshot,Location", 1),
            ("SILENT CHEAT ROOT !!", "1 DAY", 55.0, "ONLINE • SAFE", "Headshot,Location,Root panel,Safe", 1),
            ("IOS MIGUEL INDIA!!", "1 DAY SAFE", 90.0, "ONLINE • SAFE", "Iphone panel,Safe,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "3 DAYS SAFE", 180.0, "ONLINE • SAFE", "Iphone panel,Safe,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "7 DAYS SAFE", 350.0, "ONLINE • SAFE", "Iphone panel,Safe,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "14 DAYS SAFE", 600.0, "ONLINE • SAFE", "Iphone panel,Safe,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "28 DAYS SAFE", 900.0, "ONLINE • SAFE", "Iphone panel,Safe,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "1 DAY BRUTAL", 90.0, "ONLINE • SAFE", "Iphone panel,Brutal,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "3 DAYS BRUTAL", 180.0, "ONLINE • SAFE", "Iphone panel,Brutal,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "7 DAYS BRUTAL", 350.0, "ONLINE • SAFE", "Iphone panel,Brutal,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "14 DAYS BRUTAL", 500.0, "ONLINE • SAFE", "Iphone panel,Brutal,Location,Easy method", 1),
            ("IOS MIGUEL INDIA!!", "28 DAYS BRUTAL", 750.0, "ONLINE • SAFE", "Iphone panel,Brutal,Location,Easy method", 1),
            ("INVISIBLE X ROOT!!", "1 DAY", 80.0, "ONLINE • SAFE", "Streamer panel,Root hack,Main account safe,Easy method", 1),
        ]
        for prod, plan, price, badge, feats, active in seed_products:
            c.execute(
                """INSERT INTO products_catalog (product_name, plan, price, badge, features, is_active)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (prod, plan, price, badge, feats, active)
            )

    c.execute("SELECT COUNT(*) as cnt FROM keys_stock WHERE status = 'available'")
    if c.fetchone()["cnt"] == 0:
        seed_keys = [
            ("PRIME HOOK NONROOT !!", "1 Day", 12.0, "RAJA-PR1M-H00K-1DAY"),
            ("PRIME HOOK NONROOT !!", "3 Days", 35.0, "RAJA-PR1M-H00K-3DAY"),
            ("PRIME HOOK NONROOT !!", "7 Days", 70.0, "RAJA-PR1M-H00K-7DAY"),
            ("DRIP WIRE IOS + NONROOT!!", "1 Day", 15.0, "RAJA-DR1P-W1RE-1DAY"),
            ("DRIP WIRE IOS + NONROOT!!", "7 Days", 80.0, "RAJA-DR1P-W1RE-7DAY"),
        ]
        for prod, plan, price, lkey in seed_keys:
            c.execute(
                "INSERT OR IGNORE INTO keys_stock (product_name, plan, price, license_key, status) VALUES (?, ?, ?, ?, 'available')",
                (prod, plan, price, lkey)
            )

    conn.commit()
    conn.close()

def get_current_user():
    username = session.get("username")
    if not username or not session.get("authenticated"):
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if not user:
        return None
    return dict(user)

def is_admin_session(user: dict) -> bool:
    return bool(session.get("admin_unlocked")) or (str(user.get("role", "")).lower() in ("admin", "owner"))


def get_reseller_discount_percent() -> float:
    raw = os.environ.get("RESELLER_DISCOUNT_PERCENT", "").strip()
    if not raw and os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as ef:
            for line in ef:
                s = line.strip()
                if s.startswith("RESELLER_DISCOUNT_PERCENT="):
                    raw = s.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    try:
        pct = float(raw) if raw != "" else 20.0
    except ValueError:
        pct = 20.0
    return max(0.0, min(90.0, pct))

def compute_effective_price(conn, username: str, base_price: float, product_name: str = "", plan: str = "") -> tuple[float, str, float]:
    base_val = round(float(base_price or 0.0), 2)
    row = conn.execute("SELECT role FROM users WHERE username = ?", (username,)).fetchone()
    role_val = str(row["role"] if row and row["role"] else "User").strip()
    if role_val.lower() == "reseller":
        custom_reseller = None
        if product_name and plan:
            p_row = conn.execute(
                "SELECT reseller_price, price FROM products_catalog WHERE product_name = ? AND plan = ? ORDER BY id DESC LIMIT 1",
                (product_name, plan)
            ).fetchone()
            if p_row:
                if p_row["price"] is not None and float(p_row["price"]) > 0:
                    base_val = round(float(p_row["price"]), 2)
                if p_row["reseller_price"] is not None and float(p_row["reseller_price"]) > 0:
                    custom_reseller = round(float(p_row["reseller_price"]), 2)
        if custom_reseller is not None:
            disc_pct = round(max(0.0, ((base_val - custom_reseller) / base_val) * 100.0), 2) if base_val > 0 else 0.0
            return custom_reseller, role_val, disc_pct
        pct = get_reseller_discount_percent()
        final_val = round(base_val * (1.0 - pct / 100.0), 2)
        return final_val, role_val, pct
    if product_name and plan:
        p_row = conn.execute(
            "SELECT price FROM products_catalog WHERE product_name = ? AND plan = ? ORDER BY id DESC LIMIT 1",
            (product_name, plan)
        ).fetchone()
        if p_row and p_row["price"] is not None and float(p_row["price"]) > 0:
            base_val = round(float(p_row["price"]), 2)
    return base_val, role_val, 0.0

def deliver_key_to_user(conn, username: str, product: str, plan: str, price: float, now_iso: str) -> str:
    final_price, buyer_role, disc_pct = compute_effective_price(conn, username, price, product, plan)
    price = final_price

    stock_row = conn.execute(
        "SELECT id, license_key FROM keys_stock WHERE product_name = ? AND plan = ? AND status = 'available' LIMIT 1",
        (product, plan)
    ).fetchone()

    if stock_row:
        assigned_key = stock_row["license_key"]
        conn.execute(
            "UPDATE keys_stock SET status = 'sold', owner_username = ?, purchased_at = ? WHERE id = ?",
            (username, now_iso, stock_row["id"])
        )
    else:
        assigned_key = generate_license_key()
        conn.execute(
            """INSERT INTO keys_stock (product_name, plan, price, license_key, status, owner_username, resets_used, purchased_at)
               VALUES (?, ?, ?, ?, 'sold', ?, 0, ?)""",
            (product, plan, price, assigned_key, username, now_iso)
        )

    conn.execute("UPDATE users SET balance = balance - ? WHERE username = ?", (price, username))

    user_row = conn.execute("SELECT referred_by FROM users WHERE username = ?", (username,)).fetchone()
    referred_by = user_row["referred_by"] if user_row else None
    if referred_by:
        bonus = round(price * 0.10, 2)
        if bonus > 0:
            conn.execute(
                "UPDATE users SET referral_bonus = referral_bonus + ?, balance = balance + ? WHERE referral_code = ?",
                (bonus, bonus, referred_by)
            )
            conn.execute(
                "UPDATE users SET referred_spend = referred_spend + ? WHERE username = ?",
                (price, username)
            )
            referrer_user = conn.execute("SELECT username FROM users WHERE referral_code = ?", (referred_by,)).fetchone()
            if referrer_user:
                conn.execute(
                    """INSERT INTO transactions (username, type, category, amount, status, details, created_at)
                       VALUES (?, 'Referral Bonus', 'REFERRAL', ?, 'completed', ?, ?)""",
                    (referrer_user["username"], bonus, f"10% bonus from {username} ({product} - {plan})", now_iso)
                )

    conn.execute(
        """INSERT INTO transactions (username, type, category, amount, status, details, created_at)
           VALUES (?, 'Key purchase', 'KEY PURCHASE', ?, 'completed', ?, ?)""",
        (username, -round(price, 2), f"Product: {product} • Plan: {plan} • Role: {buyer_role}" + (f" ({disc_pct:g}% Reseller Off)" if disc_pct > 0 else "") + f" | Key: {assigned_key}", now_iso)
    )
    return assigned_key

def settle_order(order_id: str, gateway_ref: str = ""):
    conn = get_db()
    order = conn.execute("SELECT * FROM payment_orders WHERE order_id = ?", (order_id,)).fetchone()
    if not order:
        conn.close()
        return {"status": "error", "message": "Order not found"}

    order = dict(order)
    if int(order["credited"]) == 1:
        conn.close()
        return {"status": "paid", "already_credited": True, "order": order, "delivered_key": order.get("delivered_key", "")}

    now_iso = datetime.now().isoformat()
    amt = float(order["amount"])
    uname = order["username"]
    ref_code = gateway_ref or f"FAM-{order_id[-8:].upper()}"
    label = "FamGateway UPI QR Auto Deposit" if order["method"] == "upi" else "Binance Pay Auto Deposit"

    user_row = conn.execute("SELECT role, balance FROM users WHERE username = ?", (uname,)).fetchone()
    curr_role = user_row["role"] if user_row else "User"
    new_role = curr_role if curr_role in ("Admin", "Owner") else ("Reseller" if amt >= 1.0 else curr_role)

    conn.execute(
        "UPDATE payment_orders SET status = 'paid', credited = 1, gateway_ref = ?, paid_at = ? WHERE order_id = ?",
        (ref_code, now_iso, order_id)
    )
    conn.execute(
        "UPDATE users SET balance = balance + ?, role = ? WHERE username = ?",
        (amt, new_role, uname)
    )
    conn.execute(
        """INSERT INTO transactions (username, type, category, amount, status, details, created_at)
           VALUES (?, 'Deposit', 'DEPOSITS', ?, 'Success', ?, ?)""",
        (uname, round(amt, 2), f"{label} • Ref: {ref_code}", now_iso)
    )

    delivered_key = ""
    auto_product = (order.get("auto_product") or "").strip()
    auto_plan = (order.get("auto_plan") or "").strip()
    auto_price = float(order.get("auto_price") or 0.0)

    if auto_product and auto_plan and auto_price > 0:
        fresh_bal = float(conn.execute("SELECT balance FROM users WHERE username = ?", (uname,)).fetchone()["balance"])
        if fresh_bal >= auto_price:
            delivered_key = deliver_key_to_user(conn, uname, auto_product, auto_plan, auto_price, now_iso)
            conn.execute("UPDATE payment_orders SET delivered_key = ? WHERE order_id = ?", (delivered_key, order_id))

    conn.commit()
    updated_order = dict(conn.execute("SELECT * FROM payment_orders WHERE order_id = ?", (order_id,)).fetchone())
    conn.close()

    return {
        "status": "paid",
        "already_credited": False,
        "order": updated_order,
        "delivered_key": delivered_key
    }

def poll_famgateway_order(order_id: str, expected_amount: float = 0.0):
    if not FAMGATEWAY_API_KEY:
        return None
    headers = {
        "Authorization": f"Bearer {FAMGATEWAY_API_KEY}",
        "X-API-Key": FAMGATEWAY_API_KEY,
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    urls = [
        f"{FAMGATEWAY_STATUS_URL}?order_id={urllib.parse.quote(order_id)}&merchant_id={urllib.parse.quote(FAMGATEWAY_MERCHANT_ID)}",
        f"{FAMGATEWAY_TXNS_URL}?merchant_id={urllib.parse.quote(FAMGATEWAY_MERCHANT_ID)}&order_id={urllib.parse.quote(order_id)}",
    ]
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw_text = resp.read().decode("utf-8", errors="ignore")
                data = json.loads(raw_text)
                items = []
                if isinstance(data, dict):
                    if isinstance(data.get("data"), list):
                        items = data["data"]
                    elif isinstance(data.get("transactions"), list):
                        items = data["transactions"]
                    else:
                        items = [data]
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    oid = str(item.get("order_id") or item.get("client_txn_id") or item.get("tr") or "")
                    st = str(item.get("status") or item.get("txn_status") or item.get("payment_status") or "").lower()
                    amt = float(item.get("amount") or item.get("txn_amount") or 0.0)
                    utr = str(item.get("utr") or item.get("upi_txn_id") or item.get("ref") or "")
                    if st in ("paid", "success", "completed", "captured") and (
                        oid == order_id or (expected_amount > 0 and abs(amt - expected_amount) < 0.01)
                    ):
                        return {"paid": True, "utr": utr}
        except Exception:
            continue
    return None

@app.route("/")
def home():
    oauth_error = request.args.get("oauth_error", "")
    return render_template("index.html", oauth_error=oauth_error)

@app.route("/auth/google")
def google_oauth_start():
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return jsonify({
            "status": "error",
            "configured": False,
            "message": "Google OAuth Client ID & Client Secret সেট করা হয়নি। GOOGLE_CLIENT_ID ও GOOGLE_CLIENT_SECRET এনভায়রনমেন্ট ভ্যারিয়েবলে দিন।"
        }), 400

    state_token = uuid.uuid4().hex
    session["google_oauth_state"] = state_token
    ref_code = (request.args.get("ref") or "").strip()
    if ref_code:
        session["google_oauth_ref"] = ref_code

    redirect_uri = get_google_redirect_uri()
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state_token,
        "prompt": "select_account",
    }
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
    return redirect(auth_url)

@app.route("/auth/google/callback")
def google_oauth_callback():
    error_param = request.args.get("error")
    if error_param:
        return redirect(url_for("home", oauth_error=f"Google login cancelled/failed: {error_param}"))

    code = request.args.get("code", "")
    state_param = request.args.get("state", "")
    expected_state = session.pop("google_oauth_state", "")
    ref_code = session.pop("google_oauth_ref", "")

    if not code or not expected_state or state_param != expected_state:
        return redirect(url_for("home", oauth_error="Invalid OAuth state or authorization code."))

    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return redirect(url_for("home", oauth_error="Google OAuth credentials missing on server."))

    redirect_uri = get_google_redirect_uri()
    token_data = urllib.parse.urlencode({
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")

    try:
        token_req = urllib.request.Request(
            "https://oauth2.googleapis.com/token",
            data=token_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST"
        )
        with urllib.request.urlopen(token_req, timeout=10) as resp:
            token_payload = json.loads(resp.read().decode("utf-8"))

        access_token = token_payload.get("access_token", "")
        if not access_token:
            return redirect(url_for("home", oauth_error="Google access token not received."))

        userinfo_req = urllib.request.Request(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            method="GET"
        )
        with urllib.request.urlopen(userinfo_req, timeout=10) as uresp:
            profile = json.loads(uresp.read().decode("utf-8"))

        email = (profile.get("email") or "").strip()
        name = (profile.get("name") or profile.get("given_name") or "").strip()
        if not email:
            return redirect(url_for("home", oauth_error="Google account email not found."))

        username = sync_google_user(email=email, display_name=name, ref_code=ref_code)
        session["username"] = username
        session["authenticated"] = True
        if username == "RajaHalder1":
            session["admin_unlocked"] = True
        return redirect(url_for("home"))
    except Exception as exc:
        return redirect(url_for("home", oauth_error=f"Google OAuth error: {str(exc)[:80]}"))

@app.route("/api/state", methods=["GET"])
def api_state():
    user = get_current_user()
    if not user:
        return jsonify({
            "logged_in": False,
            "is_admin": False,
            "google_oauth_configured": bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET),
            "gateway_configured": bool(FAMGATEWAY_API_KEY),
            "gateway_dashboard_url": FAMGATEWAY_DASHBOARD_URL,
            "auto_simulate_gateway": AUTO_SIMULATE_GATEWAY,
            "upi_id": DEFAULT_UPI_ID,
            "user": {"username": "", "email": "", "role": "Guest", "balance": 0.0, "referral_code": ""},
            "stats": {"wallet_balance": 0.0, "keys_purchased": 0, "today_spend": 0.0, "total_spent": 0.0, "pending_deposits": 0},
            "catalog": [],
            "keys": [],
            "transactions": []
        })
    username = user["username"]
    admin_ok = bool(session.get("admin_unlocked"))
    conn = get_db()

    keys = [dict(r) for r in conn.execute(
        "SELECT * FROM keys_stock WHERE owner_username = ? AND status = 'sold' ORDER BY id DESC",
        (username,)
    ).fetchall()]

    txs = [dict(r) for r in conn.execute(
        "SELECT * FROM transactions WHERE username = ? ORDER BY id DESC",
        (username,)
    ).fetchall()]

    pending_cnt = conn.execute(
        "SELECT COUNT(*) as cnt FROM payment_orders WHERE username = ? AND status = 'pending'",
        (username,)
    ).fetchone()["cnt"]

    catalog_rows = [dict(r) for r in conn.execute(
        "SELECT * FROM products_catalog WHERE is_active = 1 ORDER BY id ASC"
    ).fetchall()]

    today_str = datetime.now().strftime("%Y-%m-%d")
    today_spend = 0.0
    total_spent = 0.0
    for t in txs:
        if t["category"] == "KEY PURCHASE" and t["amount"] < 0:
            spent_val = abs(float(t["amount"]))
            total_spent += spent_val
            if str(t["created_at"]).startswith(today_str):
                today_spend += spent_val

    invited_rows = conn.execute(
        "SELECT username, email, role, referred_spend, created_at FROM users WHERE referred_by = ? ORDER BY id DESC",
        (user["referral_code"],)
    ).fetchall()
    invited_friends = [dict(r) for r in invited_rows]
    total_referrals = len(invited_friends)

    ref_purchases = conn.execute(
        """SELECT COUNT(*) as cnt, COALESCE(SUM(ABS(amount)), 0) as spend
           FROM transactions
           WHERE category = 'KEY PURCHASE' AND username IN (SELECT username FROM users WHERE referred_by = ?)""",
        (user["referral_code"],)
    ).fetchone()

    admin_data = None
    if admin_ok:
        all_users = [dict(r) for r in conn.execute(
            "SELECT id, username, email, role, balance, referral_bonus, created_at FROM users ORDER BY id DESC"
        ).fetchall()]
        all_stock = [dict(r) for r in conn.execute(
            "SELECT * FROM keys_stock ORDER BY id DESC LIMIT 100"
        ).fetchall()]
        all_orders = [dict(r) for r in conn.execute(
            "SELECT * FROM payment_orders ORDER BY id DESC LIMIT 50"
        ).fetchall()]
        all_txs = [dict(r) for r in conn.execute(
            "SELECT * FROM transactions ORDER BY id DESC LIMIT 60"
        ).fetchall()]
        all_catalog = [dict(r) for r in conn.execute(
            "SELECT * FROM products_catalog ORDER BY id ASC"
        ).fetchall()]
        rev_row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) as total_dep FROM transactions WHERE category = 'DEPOSITS' AND amount > 0"
        ).fetchone()
        avail_keys_cnt = conn.execute("SELECT COUNT(*) as c FROM keys_stock WHERE status = 'available'").fetchone()["c"]
        sold_keys_cnt = conn.execute("SELECT COUNT(*) as c FROM keys_stock WHERE status = 'sold'").fetchone()["c"]

        admin_data = {
            "stats": {
                "total_users": len(all_users),
                "total_deposits": round(float(rev_row["total_dep"]), 2),
                "available_keys": int(avail_keys_cnt),
                "sold_keys": int(sold_keys_cnt),
                "pending_orders": sum(1 for o in all_orders if o["status"] == "pending"),
            },
            "users": all_users,
            "stock": all_stock,
            "stock_counts": {
                f"{(r['product_name'] or '').strip().lower()}||{(r['plan'] or '').strip().lower()}": int(r["cnt"])
                for r in conn.execute(
                    "SELECT product_name, plan, COUNT(*) as cnt FROM keys_stock WHERE status = 'available' GROUP BY LOWER(TRIM(product_name)), LOWER(TRIM(plan))"
                ).fetchall()
            },
            "orders": all_orders,
            "transactions": all_txs,
            "catalog": all_catalog,
        }

    conn.close()

    return jsonify({
        "logged_in": bool(session.get("authenticated", False)),
        "is_admin": admin_ok,
        "google_oauth_configured": bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET),
        "gateway_configured": bool(FAMGATEWAY_API_KEY),
        "gateway_dashboard_url": FAMGATEWAY_DASHBOARD_URL,
        "auto_simulate_gateway": AUTO_SIMULATE_GATEWAY,
        "upi_id": DEFAULT_UPI_ID,
        "user": {
            "username": user["username"],
            "email": user["email"],
            "phone": user["phone"] or "—",
            "role": user["role"],
            "balance": round(float(user["balance"]), 2),
            "referral_code": user["referral_code"],
            "referral_bonus": round(float(user["referral_bonus"]), 2),
            "referred_spend": round(float(user["referred_spend"]), 2),
            "two_fa_enabled": bool(user["two_fa_enabled"]),
        },
        "stats": {
            "wallet_balance": round(float(user["balance"]), 2),
            "keys_purchased": len(keys),
            "today_spend": round(today_spend, 2),
            "total_spent": round(total_spent, 2),
            "pending_deposits": int(pending_cnt),
            "referral_withdraw": 0.00,
        },
        "referral_stats": {
            "total_referrals": total_referrals,
            "total_purchases": int(ref_purchases["cnt"]),
            "referred_spend": round(float(ref_purchases["spend"]), 2),
            "your_bonus": round(float(user["referral_bonus"]), 2),
            "invited_friends": invited_friends,
        },
        "catalog": catalog_rows,
        "keys": keys,
        "transactions": txs,
        "admin": admin_data,
    })

@app.route("/api/admin/unlock", methods=["POST"])
def api_admin_unlock():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    data = request.json or {}
    pin = (data.get("pin") or "").strip()
    user = get_current_user()
    if pin == ADMIN_SECRET_PIN or str(user.get("role", "")).lower() in ("admin", "owner"):
        session["admin_unlocked"] = True
        return jsonify({"status": "success", "message": "Admin Website System unlocked!"})
    return jsonify({"status": "error", "message": "Invalid Admin PIN"}), 403

@app.route("/api/admin/lock", methods=["POST"])
def api_admin_lock():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    session["admin_unlocked"] = False
    return jsonify({"status": "success", "message": "Admin session locked."})

@app.route("/api/admin/balance", methods=["POST"])
def api_admin_balance():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.json or {}
    target_user = (data.get("username") or "").strip()
    action_type = (data.get("action") or "add").strip()
    try:
        amt = round(float(data.get("amount", 0)), 2)
    except (TypeError, ValueError):
        amt = 0.0
    if not target_user or amt <= 0:
        return jsonify({"status": "error", "message": "Valid username and positive amount required"}), 400

    conn = get_db()
    row = conn.execute("SELECT balance FROM users WHERE username = ?", (target_user,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "error", "message": "User not found"}), 404

    now_iso = datetime.now().isoformat()
    if action_type == "sub":
        delta = -amt
        conn.execute("UPDATE users SET balance = MAX(0, balance - ?) WHERE username = ?", (amt, target_user))
        label = f"Admin balance deducted (-₹{amt:.2f}) by {user['username']}"
    else:
        delta = amt
        conn.execute("UPDATE users SET balance = balance + ? WHERE username = ?", (amt, target_user))
        label = f"Admin balance added (+₹{amt:.2f}) by {user['username']}"

    conn.execute(
        """INSERT INTO transactions (username, type, category, amount, status, details, created_at)
           VALUES (?, 'Admin Balance', 'ADMIN', ?, 'Success', ?, ?)""",
        (target_user, delta, label, now_iso)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": f"Updated {target_user} balance by {'+' if delta > 0 else ''}₹{amt:.2f}"})

@app.route("/api/admin/role", methods=["POST"])
def api_admin_role():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.json or {}
    target_user = (data.get("username") or "").strip()
    new_role = (data.get("role") or "Reseller").strip()
    if new_role not in ("User", "Reseller", "Admin"):
        return jsonify({"status": "error", "message": "Invalid role"}), 400
    conn = get_db()
    conn.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, target_user))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": f"{target_user} role set to {new_role}"})

@app.route("/api/admin/add_keys", methods=["POST"])
def api_admin_add_keys():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.json or {}
    product_name = (data.get("product_name") or "PRIME HOOK NONROOT !!").strip()
    plan = (data.get("plan") or "1 Day").strip()
    try:
        price = float(data.get("price", 12.0))
    except (TypeError, ValueError):
        price = 12.0
    raw_keys = (data.get("keys_text") or "").strip()
    lines = [ln.strip() for ln in raw_keys.splitlines() if ln.strip()]
    if not lines:
        lines = [generate_license_key() for _ in range(3)]

    conn = get_db()
    added = 0
    for k in lines:
        try:
            conn.execute(
                """INSERT INTO keys_stock (product_name, plan, price, license_key, status)
                   VALUES (?, ?, ?, ?, 'available')""",
                (product_name, plan, price, k)
            )
            added += 1
        except sqlite3.IntegrityError:
            continue
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "added": added, "message": f"Added {added} key(s) to {product_name} ({plan})"})

@app.route("/api/admin/add_product", methods=["POST"])
def api_admin_add_product():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.json or {}
    product_name = (data.get("product_name") or "").strip()
    plan = (data.get("plan") or "1 Day").strip()
    try:
        price = float(data.get("price", 10.0))
    except (TypeError, ValueError):
        price = 10.0
    raw_reseller = data.get("reseller_price", None)
    try:
        reseller_price = float(raw_reseller) if raw_reseller not in (None, "", "null") else None
        if reseller_price is not None and reseller_price <= 0:
            reseller_price = None
    except (TypeError, ValueError):
        reseller_price = None
    badge = (data.get("badge") or "ONLINE • SAFE").strip()
    features = (data.get("features") or "Headshot,Location,Nonroot,Simple setup").strip()
    if not product_name:
        return jsonify({"status": "error", "message": "Product name required"}), 400

    conn = get_db()
    conn.execute(
        """INSERT INTO products_catalog (product_name, plan, price, reseller_price, badge, features, is_active)
           VALUES (?, ?, ?, ?, ?, ?, 1)""",
        (product_name, plan, price, reseller_price, badge, features)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": f"Added plan {product_name} - {plan} (₹{price:.2f})"})


@app.route("/api/admin/edit_product/<int:prod_id>", methods=["POST"])
def api_admin_edit_product(prod_id):
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.json or {}
    product_name = (data.get("product_name") or "").strip()
    plan = (data.get("plan") or "1 Day").strip()
    if not product_name:
        return jsonify({"status": "error", "message": "Product name required"}), 400
    try:
        price = float(data.get("price", 10.0))
        if price < 0:
            price = 0.0
    except (TypeError, ValueError):
        price = 10.0

    raw_reseller = data.get("reseller_price", None)
    try:
        if raw_reseller is None or str(raw_reseller).strip() == "" or str(raw_reseller).strip().lower() == "null":
            reseller_price = None
        else:
            rp = float(raw_reseller)
            reseller_price = round(rp, 2) if rp > 0 else None
    except (TypeError, ValueError):
        reseller_price = None

    badge = (data.get("badge") or "ONLINE • SAFE").strip()
    features = (data.get("features") or "Headshot,Location,Nonroot,Simple setup").strip()

    conn = get_db()
    existing = conn.execute("SELECT id FROM products_catalog WHERE id = ?", (prod_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"status": "error", "message": "Product plan not found"}), 404
    conn.execute(
        """UPDATE products_catalog
           SET product_name = ?, plan = ?, price = ?, reseller_price = ?, badge = ?, features = ?
           WHERE id = ?""",
        (product_name, plan, round(price, 2), reseller_price, badge, features, prod_id)
    )
    conn.commit()
    conn.close()
    return jsonify({
        "status": "success",
        "message": f"Updated {product_name} - {plan} (User: ₹{price:.2f}" + (f", Reseller: ₹{reseller_price:.2f}" if reseller_price is not None else "") + ")"
    })

@app.route("/api/admin/delete_product/<int:prod_id>", methods=["POST"])
def api_admin_delete_product(prod_id):
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    conn = get_db()
    conn.execute("DELETE FROM products_catalog WHERE id = ?", (prod_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "Product plan deleted"})

@app.route("/api/admin/settle_order/<order_id>", methods=["POST"])
def api_admin_settle_order(order_id):
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    user = get_current_user()
    if not is_admin_session(user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    settled = settle_order(order_id, f"ADMIN-{user['username']}")
    if settled["status"] == "error":
        return jsonify(settled), 404
    dkey = settled.get("delivered_key", "")
    return jsonify({
        "status": "success",
        "delivered_key": dkey,
        "message": f"Order {order_id} settled & key delivered: {dkey}" if dkey else f"Order {order_id} settled!"
    })

@app.route("/api/auth", methods=["POST"])
def api_auth():
    data = request.json or {}
    mode = data.get("mode", "signin")
    provider = (data.get("provider") or "local").strip().lower()
    identifier = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    ref_code = (data.get("ref") or "").strip()

    if provider == "google" and mode != "register":
        return jsonify({
            "status": "error",
            "message": "Google অ্যাকাউন্ট নির্বাচন হয়েছে—লগইন করতে সঠিক Username/Email এবং Password দিন।"
        }), 401

    conn = get_db()
    if mode == "register":
        if not identifier or not email or len(password) < 4:
            conn.close()
            return jsonify({"status": "error", "message": "Please fill username, email and password."}), 400

        existing = conn.execute("SELECT id FROM users WHERE username = ? OR email = ?", (identifier, email)).fetchone()
        if existing:
            conn.close()
            return jsonify({"status": "error", "message": "Username or email already exists."}), 400

        new_ref = generate_ref_code()
        referrer = None
        if ref_code:
            ref_owner = conn.execute("SELECT referral_code FROM users WHERE referral_code = ?", (ref_code,)).fetchone()
            if ref_owner:
                referrer = ref_owner["referral_code"]

        conn.execute("""INSERT INTO users
            (username, email, phone, password_hash, two_fa_enabled, balance, referral_bonus, referred_spend, referral_code, referred_by, role, created_at)
            VALUES (?, ?, '', ?, 0, 0.0, 0.0, 0.0, ?, ?, 'User', ?)""",
            (identifier, email, hash_pass(password), new_ref, referrer, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
        session["username"] = identifier
        session["authenticated"] = True
        session["admin_unlocked"] = False
        return jsonify({"status": "success", "username": identifier})

    if not identifier or not password:
        conn.close()
        return jsonify({"status": "error", "message": "সঠিক Username/Email এবং Password দিন।"}), 401

    user = conn.execute("SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier)).fetchone()
    if not user:
        conn.close()
        return jsonify({"status": "error", "message": "এই Username বা Email পাওয়া যায়নি। আগে Register করুন অথবা Google দিয়ে লগইন করুন।"}), 401

    if user["password_hash"] != hash_pass(password):
        conn.close()
        return jsonify({"status": "error", "message": "ভুল Password দিয়েছেন! সঠিক Password দিন।"}), 401

    conn.close()
    session["username"] = user["username"]
    session["authenticated"] = True
    if str(user["role"]).lower() in ("admin", "owner"):
        session["admin_unlocked"] = True
    return jsonify({"status": "success", "username": user["username"]})

@app.route("/api/logout", methods=["POST"])
def api_logout():
    session["authenticated"] = False
    session["admin_unlocked"] = False
    return jsonify({"status": "success"})

@app.route("/api/payment/create", methods=["POST"])
def api_payment_create():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    data = request.json or {}
    method = data.get("method", "upi")
    auto_product = (data.get("auto_product") or "").strip()
    auto_plan = (data.get("auto_plan") or "").strip()
    try:
        auto_price = round(float(data.get("auto_price", 0)), 2)
    except (TypeError, ValueError):
        auto_price = 0.0

    try:
        amount = round(float(data.get("amount", 0)), 2)
    except (TypeError, ValueError):
        amount = 0.0

    if amount < 1.0:
        return jsonify({"status": "error", "message": "Minimum deposit is ₹1.00"}), 400

    user = get_current_user()
    username = user["username"]
    order_id = f"FAM{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
    note = f"{auto_product[:18]} {auto_plan}" if auto_product else f"RAJA PANEL {username}"
    upi_uri = build_upi_intent(amount, order_id, note)
    now_iso = datetime.now().isoformat()

    conn = get_db()
    conn.execute(
        """INSERT INTO payment_orders
           (order_id, username, method, amount, upi_uri, auto_product, auto_plan, auto_price, status, credited, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0, ?)""",
        (order_id, username, method, amount, upi_uri, auto_product, auto_plan, auto_price, now_iso)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "status": "success",
        "order": {
            "order_id": order_id,
            "method": method,
            "amount": amount,
            "upi_uri": upi_uri,
            "upi_id": DEFAULT_UPI_ID,
            "payee_name": DEFAULT_PAYEE_NAME,
            "auto_product": auto_product,
            "auto_plan": auto_plan,
            "auto_price": auto_price,
            "gateway_dashboard_url": FAMGATEWAY_DASHBOARD_URL,
            "status": "pending",
            "auto_simulate_gateway": AUTO_SIMULATE_GATEWAY,
        }
    })

@app.route("/api/payment/status/<order_id>", methods=["GET"])
def api_payment_status(order_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM payment_orders WHERE order_id = ?", (order_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"status": "error", "message": "Order not found"}), 404

    order = dict(row)
    if order["status"] == "pending":
        gw_res = poll_famgateway_order(order_id, float(order["amount"]))
        if gw_res and gw_res.get("paid"):
            settled = settle_order(order_id, gw_res.get("utr", ""))
            return jsonify({
                "status": "paid",
                "order": settled["order"],
                "delivered_key": settled.get("delivered_key", ""),
                "message": "FamGateway payment confirmed! Key auto-delivered!" if settled.get("delivered_key") else "FamGateway payment confirmed & wallet credited!"
            })

    return jsonify({"status": order["status"], "order": order, "delivered_key": order.get("delivered_key", "")})

@app.route("/api/payment/confirm/<order_id>", methods=["POST"])
def api_payment_confirm(order_id):
    data = request.json or {}
    utr = (data.get("utr") or "").strip()
    settled = settle_order(order_id, utr)
    if settled["status"] == "error":
        return jsonify(settled), 404
    dkey = settled.get("delivered_key", "")
    msg = f"Payment verified & Key auto-delivered: {dkey}" if dkey else f"₹{float(settled['order']['amount']):.2f} auto-credited & Reseller role active!"
    return jsonify({
        "status": "success",
        "order": settled["order"],
        "delivered_key": dkey,
        "message": msg
    })

@app.route("/api/payment/webhook/famgateway", methods=["POST"])
def api_famgateway_webhook():
    data = request.json or request.form.to_dict() or {}
    order_id = (data.get("order_id") or data.get("client_txn_id") or data.get("tr") or "").strip()
    status_val = str(data.get("status") or data.get("txn_status") or "paid").lower()
    utr = (data.get("utr") or data.get("upi_txn_id") or data.get("gateway_ref") or "").strip()

    if not order_id:
        return jsonify({"status": "error", "message": "order_id missing"}), 400

    if status_val in ("paid", "success", "completed", "captured"):
        settled = settle_order(order_id, utr)
        if settled["status"] == "error":
            return jsonify(settled), 404
        return jsonify({
            "status": "ok",
            "order_id": order_id,
            "credited": True,
            "delivered_key": settled.get("delivered_key", "")
        })

    return jsonify({"status": "ignored", "received_status": status_val})

@app.route("/api/buy_key", methods=["POST"])
def api_buy_key():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    data = request.json or {}
    product = data.get("product", "PRIME HOOK NONROOT !!")
    plan = data.get("plan", "1 Day")
    try:
        price = float(data.get("price", 0))
    except (TypeError, ValueError):
        price = 0.0

    user = get_current_user()
    username = user["username"]

    if float(user["balance"]) < price:
        return jsonify({
            "status": "need_payment",
            "message": "Balance কম আছে—QR পেমেন্ট হলেই অটো Key ডেলিভারি হবে!",
            "product": product,
            "plan": plan,
            "price": price
        }), 200

    now_iso = datetime.now().isoformat()
    conn = get_db()
    assigned_key = deliver_key_to_user(conn, username, product, plan, price, now_iso)
    conn.commit()
    conn.close()

    return jsonify({
        "status": "success",
        "key": assigned_key,
        "product": product,
        "plan": plan,
        "price": price,
        "message": f"Key auto-delivered: {assigned_key}"
    })

@app.route("/api/reset_key", methods=["POST"])
def api_reset_key():
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    data = request.json or {}
    license_key = data.get("license_key")
    user = get_current_user()
    username = user["username"]

    conn = get_db()
    row = conn.execute(
        "SELECT id, resets_used FROM keys_stock WHERE license_key = ? AND owner_username = ?",
        (license_key, username)
    ).fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "error", "message": "Key not found."}), 404

    new_resets = int(row["resets_used"]) + 1
    conn.execute("UPDATE keys_stock SET resets_used = ? WHERE id = ?", (new_resets, row["id"]))
    conn.commit()
    conn.close()

    return jsonify({
        "status": "success",
        "resets_used": new_resets,
        "message": f"HWID auto-reset completed for {license_key} (Reset #{new_resets})"
    })

@app.post("/api/payment/cancel/<order_id>")
def api_payment_cancel(order_id: str):
    if not get_current_user():
        return jsonify({"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}), 401
    with get_db() as conn:
        order = conn.execute("SELECT * FROM payment_orders WHERE order_id = ?", (order_id,)).fetchone()
        if not order:
            return jsonify({"status": "error", "message": "Order not found"}), 404
        if order["status"] == "pending":
            conn.execute("UPDATE payment_orders SET status = 'cancelled' WHERE order_id = ?", (order_id,))
    return jsonify({"status": "success", "message": "Deposit cancelled"})



@app.route("/api/auth/request_reset", methods=["POST"])
def api_request_password_reset():
    data = request.json or {}
    identifier = (data.get("identifier") or data.get("username") or data.get("email") or "").strip()
    if not identifier:
        return jsonify({"status": "error", "message": "দয়া করে আপনার Username বা Gmail দিন।"}), 400

    conn = get_db()
    user = conn.execute(
        "SELECT id, username, email FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
        (identifier, identifier)
    ).fetchone()
    if not user:
        conn.close()
        return jsonify({"status": "error", "message": "এই Username বা Email দিয়ে কোনো অ্যাকাউন্ট পাওয়া যায়নি।"}), 404

    code = "".join(random.choices(string.digits, k=6))
    now_dt = datetime.now()
    now_iso = now_dt.isoformat()
    # Expire in 15 minutes
    exp_iso = datetime.fromtimestamp(now_dt.timestamp() + 900).isoformat()

    conn.execute("UPDATE password_resets SET is_used = 1 WHERE LOWER(username) = LOWER(?) AND is_used = 0", (user["username"],))
    conn.execute(
        """INSERT INTO password_resets (username, email, reset_code, is_used, expires_at, created_at)
           VALUES (?, ?, ?, 0, ?, ?)""",
        (user["username"], user["email"], code, exp_iso, now_iso)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "status": "success",
        "username": user["username"],
        "email": user["email"],
        "reset_code": code,
        "expires_in_minutes": 15,
        "message": f"{user['email']} অ্যাকাউন্টের জন্য ৬-ডিজিট Reset Code তৈরি হয়েছে।"
    })

@app.route("/api/auth/confirm_reset", methods=["POST"])
def api_confirm_password_reset():
    data = request.json or {}
    identifier = (data.get("identifier") or data.get("username") or data.get("email") or "").strip()
    code = (data.get("code") or "").strip()
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""

    if not identifier or not code:
        return jsonify({"status": "error", "message": "Username/Email এবং ৬-ডিজিট Reset Code দিন।"}), 400
    if len(new_password) < 6:
        return jsonify({"status": "error", "message": "নতুন Password কমপক্ষে ৬ অক্ষরের হতে হবে।"}), 400
    if confirm_password and new_password != confirm_password:
        return jsonify({"status": "error", "message": "New Password এবং Confirm Password মিলছে না।"}), 400

    conn = get_db()
    user = conn.execute(
        "SELECT id, username, email FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
        (identifier, identifier)
    ).fetchone()
    if not user:
        conn.close()
        return jsonify({"status": "error", "message": "অ্যাকাউন্ট পাওয়া যায়নি।"}), 404

    reset_row = conn.execute(
        """SELECT * FROM password_resets
           WHERE LOWER(username) = LOWER(?) AND reset_code = ? AND is_used = 0
           ORDER BY id DESC LIMIT 1""",
        (user["username"], code)
    ).fetchone()

    if not reset_row:
        conn.close()
        return jsonify({"status": "error", "message": "ভুল Reset Code দিয়েছেন অথবা কোডটি ইতিমধ্যে ব্যবহৃত হয়েছে।"}), 400

    try:
        if datetime.now() > datetime.fromisoformat(reset_row["expires_at"]):
            conn.close()
            return jsonify({"status": "error", "message": "Reset Code-এর মেয়াদ শেষ হয়ে গেছে। নতুন কোড নিন।"}), 400
    except Exception:
        pass

    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_pass(new_password), user["id"])
    )
    conn.execute(
        "UPDATE password_resets SET is_used = 1 WHERE id = ?",
        (reset_row["id"],)
    )
    conn.commit()
    conn.close()

    session["username"] = user["username"]
    session["authenticated"] = True
    if str(user["username"]) == "RajaHalder1":
        session["admin_unlocked"] = True

    return jsonify({
        "status": "success",
        "username": user["username"],
        "message": f"{user['username']}-এর পাসওয়ার্ড সফলভাবে রিসেট হয়েছে!"
    })


# === RAJA DYNAMIC FAMGATEWAY QR ROUTES ===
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
    api_key = _fg_get_env("FAMGATEWAY_API_KEY", "").strip()
    upi_id_env = _fg_get_env("UPI_ID", "raja2580@fam").strip() or "raja2580@fam"
    gw_resp = {}
    fallback_mode = False

    if api_key:
        try:
            gw_resp = create_famgateway_order(amount=amount, customer_name=username)
        except Exception:
            fallback_mode = True
            gw_resp = {}
    else:
        fallback_mode = True

    order_id = str(
        gw_resp.get("order_id")
        or gw_resp.get("id")
        or gw_resp.get("txn_id")
        or ""
    ).strip()

    if not order_id:
        fallback_mode = True
        order_id = f"RAJA{int(time.time())}{uuid.uuid4().hex[:6].upper()}"

    import urllib.parse as _up
    default_intent = (
        f"upi://pay?pa={_up.quote(upi_id_env)}"
        f"&pn={_up.quote('RAJA KEY STORE')}"
        f"&tn={_up.quote(order_id)}"
        f"&am={_up.quote(f'{float(amount):.2f}')}&cu=INR"
    )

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
        "upi_intent": upi_intent or default_intent,
        "fallback_mode": fallback_mode,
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

# === DIRECT FAMGATEWAY HELPER FUNCTIONS ===
import json as _fg_json
import os as _fg_os
import urllib.parse as _fg_parse
import urllib.request as _fg_req

def _fg_get_env(key, default=""):
    val = _fg_os.environ.get(key)
    if val is not None and val.strip() != "":
        return val.strip()
    env_p = _fg_os.path.join(_fg_os.path.dirname(_fg_os.path.abspath(__file__)), ".env")
    if _fg_os.path.exists(env_p):
        with open(env_p, "r", encoding="utf-8") as ef:
            for line in ef:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip() == key:
                    return v.strip().strip('"').strip("'")
    return default

try:
    from dotenv import load_dotenv as _fg_load_dotenv
    _fg_load_dotenv(_fg_os.path.join(_fg_os.path.dirname(_fg_os.path.abspath(__file__)), '.env'))
except Exception:
    pass

def create_famgateway_order(amount, customer_name="RajaHalder1", redirect_url=""):
    api_key = _fg_get_env("FAMGATEWAY_API_KEY", "").strip()
    base_url = (_fg_get_env("FAMGATEWAY_BASE_URL", "https://famgateway.in").strip().rstrip("/")) or "https://famgateway.in"
    url = f"{base_url}/api/create-order"
    payload = {
        "api_key": api_key,
        "amount": round(float(amount), 2),
        "customer_name": customer_name,
    }
    if redirect_url:
        payload["redirect_url"] = redirect_url
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Android 14; Mobile)",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
        headers["X-Api-Key"] = api_key
    req = _fg_req.Request(
        url,
        data=_fg_json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with _fg_req.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        parsed = _fg_json.loads(raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("data"), dict):
            merged = dict(parsed)
            merged.update(parsed["data"])
            return merged
        return parsed if isinstance(parsed, dict) else {"raw": raw}

def check_famgateway_order_status(order_id):
    api_key = _fg_get_env("FAMGATEWAY_API_KEY", "").strip()
    base_url = (_fg_get_env("FAMGATEWAY_BASE_URL", "https://famgateway.in").strip().rstrip("/")) or "https://famgateway.in"
    oid = _fg_parse.quote(str(order_id).strip())
    key_q = _fg_parse.quote(api_key)
    url = f"{base_url}/api/checkout-status.php?order_id={oid}&api_key={key_q}"
    req = _fg_req.Request(
        url,
        headers={
            "Accept": "application/json, */*",
            "User-Agent": "Mozilla/5.0 (Android 14; Mobile)",
        },
        method="GET",
    )
    with _fg_req.urlopen(req, timeout=12) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        parsed = _fg_json.loads(raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("data"), dict):
            merged = dict(parsed)
            merged.update(parsed["data"])
            return merged
        return parsed if isinstance(parsed, dict) else {"raw": raw}
# === END DIRECT FAMGATEWAY HELPER FUNCTIONS ===



def resolve_price_for_user(regular_price, reseller_price=None, role="User"):
    reg = float(regular_price or 0)
    if str(role or "User").strip().lower() == "reseller" and reseller_price is not None and str(reseller_price).strip() != "":
        try:
            rp = float(reseller_price)
            if rp > 0:
                return round(rp, 2)
        except Exception:
            pass
    return round(reg, 2)


@app.route("/api/admin/set-reseller-price", methods=["POST"])
def api_admin_set_reseller_price():
    u = current_user()
    if not u or str(u.get("role", "")).lower() != "admin":
        return jsonify({"ok": False, "error": "Admin access required"}), 403
    data = request.get_json(silent=True) or {}
    product_id = data.get("id") or data.get("product_id")
    raw_rp = data.get("reseller_price", None)
    if not product_id:
        return jsonify({"ok": False, "error": "Product ID required"}), 400
    rp_val = None
    if raw_rp is not None and str(raw_rp).strip() != "":
        try:
            rp_val = round(float(raw_rp), 2)
            if rp_val < 0:
                return jsonify({"ok": False, "error": "Invalid price"}), 400
        except Exception:
            return jsonify({"ok": False, "error": "Invalid number"}), 400
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("UPDATE products_catalog SET reseller_price = ? WHERE id = ?", (rp_val, int(product_id)))
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "id": int(product_id), "reseller_price": rp_val})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


UPLOAD_VIDEO_DIR = os.path.join("static", "uploads", "videos")
os.makedirs(UPLOAD_VIDEO_DIR, exist_ok=True)

@app.route("/api/product-videos", methods=["GET"])
def api_get_product_videos():
    try:
        conn = get_db()
        rows = conn.execute("SELECT product_name, video_url, updated_at FROM product_videos").fetchall()
        conn.close()
        videos = {r["product_name"]: r["video_url"] for r in rows}
        return jsonify({"ok": True, "videos": videos})
    except Exception as e:
        return jsonify({"ok": False, "videos": {}, "error": str(e)})



def api_get_product_videos_v2():
    conn = get_db()
    _ensure_video_cols(conn)
    mapping = {}
    try:
        rows = conn.execute("SELECT name, video_url FROM products WHERE video_url IS NOT NULL AND TRIM(video_url) != ''").fetchall()
        for r in rows:
            p_name = (r["name"] or "").strip()
            v_url = (r["video_url"] or "").strip()
            if p_name and v_url:
                mapping[p_name] = v_url
    except Exception:
        pass
    try:
        rows = conn.execute("SELECT product_name AS name, video_url FROM products_catalog WHERE video_url IS NOT NULL AND TRIM(video_url) != ''").fetchall()
        for r in rows:
            p_name = (r["name"] or "").strip()
            v_url = (r["video_url"] or "").strip()
            if p_name and v_url:
                mapping[p_name] = v_url
    except Exception:
        pass
    conn.close()
    return jsonify({"status": "success", "videos": mapping})

@app.route("/api/set_product_video", methods=["POST"])
def api_set_product_video():
    current_user = get_current_user()
    if not current_user:
        return jsonify({"status": "error", "message": "Login required"}), 401
    if not is_admin_session(current_user):
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.json or {}
    prod_name = (data.get("product_name") or "").strip()
    vid_url = (data.get("video_url") or "").strip()
    if not prod_name:
        return jsonify({"status": "error", "message": "Product name required"}), 400
    conn = get_db()
    _ensure_video_cols(conn)
    try:
        conn.execute("UPDATE products SET video_url = ? WHERE name = ?", (vid_url, prod_name))
    except Exception:
        pass
    try:
        conn.execute("UPDATE products_catalog SET video_url = ? WHERE product_name = ?", (vid_url, prod_name))
    except Exception:
        pass
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "product_name": prod_name, "video_url": vid_url})
# === END PRODUCT VIDEO PERSISTENCE BLOCK ===





def _raja_ensure_video_table(conn=None):
    own = False
    if conn is None:
        conn = get_db()
        own = True
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS product_videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT UNIQUE NOT NULL,
            video_url TEXT NOT NULL,
            updated_at TEXT
        )
    """)
    cols = [r[1] for r in cur.execute("PRAGMA table_info(product_videos)").fetchall()]
    if "updated_at" not in cols:
        cur.execute("ALTER TABLE product_videos ADD COLUMN updated_at TEXT")
    conn.commit()
    if own:
        conn.close()

@app.route("/api/product_videos", methods=["GET"])
def raja_get_product_videos_clean():
    try:
        conn = get_db()
        _raja_ensure_video_table(conn)
        rows = conn.execute("SELECT product_name, video_url FROM product_videos").fetchall()
        conn.close()
        videos = {}
        for r in rows:
            pname = r["product_name"] if hasattr(r, "keys") else r[0]
            vurl = r["video_url"] if hasattr(r, "keys") else r[1]
            if pname and vurl:
                videos[pname] = vurl
        return jsonify({"ok": True, "videos": videos})
    except Exception as e:
        return jsonify({"ok": False, "videos": {}, "error": str(e)}), 500

@app.route("/api/admin/product-video", methods=["POST"])
def raja_upload_product_video_clean():
    current_user = get_current_user()
    if not current_user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    if not is_admin_session(current_user):
        return jsonify({"ok": False, "error": "Admin access required"}), 403
    try:
        product_name = (request.form.get("product_name") or request.form.get("name") or "").strip()
        if not product_name and request.is_json:
            j = request.get_json(silent=True) or {}
            product_name = (j.get("product_name") or j.get("name") or "").strip()
        if not product_name:
            return jsonify({"ok": False, "error": "Product name missing"}), 400

        up_file = None
        if request.files:
            up_file = request.files.get("video_file") or request.files.get("file") or request.files.get("video")
            if not up_file and len(request.files) > 0:
                up_file = next(iter(request.files.values()))

        if not up_file or not getattr(up_file, "filename", ""):
            return jsonify({"ok": False, "error": "No video file selected"}), 400

        raw_name = os.path.basename(up_file.filename)
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name) or "video.mp4"
        if not any(safe_name.lower().endswith(ext) for ext in (".mp4", ".webm", ".ogg", ".mov", ".m4v")):
            safe_name += ".mp4"

        fname = f"vid_{int(time.time())}_{safe_name}"
        vid_dir = os.path.join(app.root_path, "static", "uploads", "videos")
        os.makedirs(vid_dir, exist_ok=True)
        full_path = os.path.join(vid_dir, fname)
        up_file.save(full_path)

        video_url = f"/static/uploads/videos/{fname}"
        now_iso = datetime.now(timezone.utc).isoformat()

        conn = get_db()
        _raja_ensure_video_table(conn)
        conn.execute("""
            INSERT INTO product_videos (product_name, video_url, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(product_name) DO UPDATE SET
                video_url = excluded.video_url,
                updated_at = excluded.updated_at
        """, (product_name, video_url, now_iso))
        conn.commit()
        conn.close()

        return jsonify({"ok": True, "product_name": product_name, "video_url": video_url})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/admin/product-video/delete", methods=["POST"])
def raja_delete_product_video_clean():
    current_user = get_current_user()
    if not current_user:
        return jsonify({"ok": False, "error": "Login required"}), 401
    if not is_admin_session(current_user):
        return jsonify({"ok": False, "error": "Admin access required"}), 403
    try:
        data = request.get_json(silent=True) or {}
        product_name = (
            data.get("product_name")
            or data.get("name")
            or request.form.get("product_name")
            or request.form.get("name")
            or ""
        ).strip()
        if not product_name:
            return jsonify({"ok": False, "error": "Product name missing"}), 400

        conn = get_db()
        _raja_ensure_video_table(conn)
        row = conn.execute("SELECT video_url FROM product_videos WHERE product_name = ?", (product_name,)).fetchone()
        video_url = ""
        if row:
            video_url = (row["video_url"] if hasattr(row, "keys") else row[0]) or ""

        conn.execute("DELETE FROM product_videos WHERE product_name = ?", (product_name,))
        conn.commit()
        conn.close()

        if video_url.startswith("/static/uploads/videos/"):
            rel_name = os.path.basename(video_url)
            vid_dir = os.path.realpath(os.path.join(app.root_path, "static", "uploads", "videos"))
            target = os.path.realpath(os.path.join(vid_dir, rel_name))
            if target.startswith(vid_dir + os.sep) and os.path.isfile(target):
                try:
                    os.remove(target)
                except Exception:
                    pass

        return jsonify({"ok": True, "product_name": product_name, "deleted": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/static/uploads/videos/<path:filename>")
def raja_serve_video_clean(filename):
    from flask import abort, Response
    vid_dir = os.path.realpath(os.path.join(app.root_path, "static", "uploads", "videos"))
    safe_name = os.path.basename(filename)
    full_path = os.path.realpath(os.path.join(vid_dir, safe_name))
    if not full_path.startswith(vid_dir + os.sep) or not os.path.isfile(full_path):
        abort(404)
    ext = os.path.splitext(safe_name)[1].lower()
    mime = {".mp4": "video/mp4", ".webm": "video/webm", ".ogg": "video/ogg", ".mov": "video/quicktime", ".m4v": "video/mp4"}.get(ext, "video/mp4")
    file_size = os.path.getsize(full_path)
    range_header = request.headers.get("Range", None)
    if not range_header:
        with open(full_path, "rb") as vf:
            data = vf.read()
        resp = Response(data, status=200, mimetype=mime)
        resp.headers["Accept-Ranges"] = "bytes"
        resp.headers["Content-Length"] = str(file_size)
        return resp
    import re as _re
    m = _re.search(r"bytes=(\d*)-(\d*)", range_header)
    if not m:
        abort(416)
    start = int(m.group(1)) if m.group(1) else 0
    end = int(m.group(2)) if m.group(2) else file_size - 1
    if start >= file_size or end >= file_size or start > end:
        abort(416)
    length = end - start + 1
    with open(full_path, "rb") as vf:
        vf.seek(start)
        chunk = vf.read(length)
    resp = Response(chunk, status=206, mimetype=mime, direct_passthrough=True)
    resp.headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
    resp.headers["Accept-Ranges"] = "bytes"
    resp.headers["Content-Length"] = str(length)
    return resp



def _raja_is_admin_request():
    u = get_current_user()
    if not u:
        return False
    role_ok = str(u.get("role") or "").strip().lower() == "admin"
    return bool(session.get("admin_unlocked") or role_ok)

@app.route("/api/admin/bulk_save_prices", methods=["POST"])
def api_admin_bulk_save_prices():
    if not _raja_is_admin_request():
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    data = request.get_json(silent=True) or {}
    items = data.get("items") or []
    if not isinstance(items, list) or not items:
        return jsonify({"status": "error", "message": "No plan prices provided"}), 400
    conn = get_db()
    updated = 0
    for item in items:
        try:
            pid = int(item.get("id"))
            price = float(item.get("price"))
            res_raw = item.get("reseller_price")
            if price <= 0:
                continue
            if res_raw is None or str(res_raw).strip() == "":
                res_val = None
            else:
                res_val = float(res_raw)
                if res_val < 0:
                    res_val = None
            conn.execute(
                "UPDATE products_catalog SET price = ?, reseller_price = ? WHERE id = ?",
                (price, res_val, pid)
            )
            updated += 1
        except Exception:
            continue
    conn.commit()
    return jsonify({"status": "success", "message": f"Saved prices for {updated} plan(s)"})

@app.route("/api/admin/toggle_product/<int:prod_id>", methods=["POST"])
def api_admin_toggle_product(prod_id):
    if not _raja_is_admin_request():
        return jsonify({"status": "error", "message": "Admin access required"}), 403
    conn = get_db()
    row = conn.execute("SELECT id, is_active FROM products_catalog WHERE id = ?", (prod_id,)).fetchone()
    if not row:
        return jsonify({"status": "error", "message": "Product plan not found"}), 404
    new_active = 0 if int(row["is_active"] or 0) == 1 else 1
    conn.execute("UPDATE products_catalog SET is_active = ? WHERE id = ?", (new_active, prod_id))
    conn.commit()
    return jsonify({"status": "success", "is_active": new_active, "message": "Enabled" if new_active else "Disabled"})


if __name__ == "__main__":
    init_db()
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG", "0").strip().lower() in ("1", "true", "yes"),
    )


@app.route("/api/auth/google", methods=["POST"])
def api_auth_google():
    data = request.get_json(silent=True) or {}
    credential = (data.get("credential") or "").strip()
    if not credential:
        return jsonify({"ok": False, "error": "Missing Google credential"}), 400
    try:
        resp = http_requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": credential},
            timeout=10,
        )
        if resp.status_code != 200:
            return jsonify({"ok": False, "error": "Invalid Google token"}), 401
        info = resp.json()
        if info.get("aud") != GOOGLE_CLIENT_ID:
            return jsonify({"ok": False, "error": "Client ID mismatch"}), 401
        email = (info.get("email") or "").strip().lower()
        name = (info.get("name") or email.split("@")[0] or "GoogleUser").strip()
        if not email:
            return jsonify({"ok": False, "error": "Email missing in Google token"}), 400
        return jsonify({"ok": True, "email": email, "name": name})
    except Exception:
        return jsonify({"ok": False, "error": "Google login verification failed"}), 500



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
