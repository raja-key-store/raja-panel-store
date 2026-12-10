import json
import os
import re
import sqlite3
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH") or os.path.join(BASE_DIR, "store.db")
ENV_PATH = os.path.join(BASE_DIR, ".env")


def get_env(key, default=""):
    val = os.environ.get(key)
    if val is not None and val.strip() != "":
        return val.strip()
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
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

    cur.execute("SELECT id FROM users WHERE username = ?", ("RajaHalder1",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (username, password, balance) VALUES (?, ?, ?)",
            ("RajaHalder1", "12345678", 0.0),
        )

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


def _base_url():
    b = get_env("FAMGATEWAY_BASE_URL", "https://famgateway.in").strip().rstrip("/")
    return b or "https://famgateway.in"


def create_famgateway_order(amount, customer_name="RajaHalder1", redirect_url=""):
    """
    FamGateway-এর /api/create-order এন্ডপয়েন্ট দিয়ে অর্ডার তৈরি করে।
    """
    api_key = get_env("FAMGATEWAY_API_KEY", "").strip()
    url = f"{_base_url()}/api/create-order"
    payload = {
        "api_key": api_key,
        "amount": round(float(amount), 2),
        "customer_name": customer_name,
    }
    if redirect_url:
        payload["redirect_url"] = redirect_url

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Android 14; Mobile)",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("data"), dict):
            merged = dict(parsed)
            merged.update(parsed["data"])
            return merged
        return parsed if isinstance(parsed, dict) else {"raw": raw}


def check_famgateway_order_status(order_id):
    """
    /api/checkout-status.php দিয়ে অর্ডারের স্ট্যাটাস চেক করে।
    """
    api_key = get_env("FAMGATEWAY_API_KEY", "").strip()
    oid = urllib.parse.quote(str(order_id).strip())
    key_q = urllib.parse.quote(api_key)
    url = f"{_base_url()}/api/checkout-status.php?order_id={oid}&api_key={key_q}"

    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json, */*",
            "User-Agent": "Mozilla/5.0 (Android 14; Mobile)",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("data"), dict):
            merged = dict(parsed)
            merged.update(parsed["data"])
            return merged
        return parsed if isinstance(parsed, dict) else {"raw": raw}


def verify_famgateway_transaction(expected_amount, utr="", order_id=""):
    """
    সফল পেমেন্ট যাচাই করে। পেমেন্ট সত্যিই paid/success হলে True রিটার্ন করে,
    না হলে বা pending/expired হলে False রিটার্ন করে।
    """
    oid = (order_id or "").strip()
    if not oid:
        return False, "Missing order_id for FamGateway verification"

    try:
        info = check_famgateway_order_status(oid)
        status_val = str(
            info.get("status")
            or info.get("payment_status")
            or info.get("order_status")
            or ""
        ).strip().lower()

        is_paid = bool(info.get("is_paid")) or status_val in ("captured",
            "paid",
            "success",
            "completed",
            "captured",
            "verified",
        )
        if not is_paid:
            return False, f"Payment status is '{status_val or 'pending'}'"

        paid_utr = str(info.get("utr") or info.get("bank_utr") or info.get("txn_id") or "").strip()
        if utr and paid_utr and utr.strip().lower() != paid_utr.lower():
            return False, "UTR mismatch"

        try:
            paid_amt = float(info.get("amount", expected_amount))
            if abs(paid_amt - float(expected_amount)) > 0.05:
                return False, f"Amount mismatch: expected {expected_amount}, got {paid_amt}"
        except (TypeError, ValueError):
            pass

        return True, f"Verified via FamGateway ({paid_utr or oid})"

    except Exception as exc:
        return False, f"FamGateway status check error: {exc}"


def fetch_key_from_external_api(product_code, product_name):
    """
    এক্সটার্নাল Key API সেট থাকলে সেখান থেকে Key আনে, নাহলে স্টোর Key জেনারেট করে।
    """
    api_url = (
        get_env("EXTERNAL_KEY_API_URL", "").strip()
        or get_env("NEW_PROVIDER_API_URL", "").strip()
        or get_env("TAHIR_API_URL", "").strip()
    )
    api_key = (
        get_env("EXTERNAL_KEY_API_KEY", "").strip()
        or get_env("NEW_PROVIDER_API_KEY", "").strip()
        or get_env("NEW_PROVIDER_MASTER_KEY", "").strip()
        or get_env("TAHIR_API_KEY", "").strip()
    )

    if api_url:
        days_match = re.search(r"(\d+)", f"{product_code or ''} {product_name or ''}")
        duration_val = days_match.group(1) if days_match else "1"

        prod_id_env = get_env("EXTERNAL_KEY_PRODUCT_ID", "").strip()
        duration_env = get_env("EXTERNAL_KEY_DURATION", "").strip()

        payload_dict = {
            "api_key": api_key,
            "action": get_env("EXTERNAL_KEY_ACTION", "buy").strip() or "buy",
            "product_id": prod_id_env or (product_code or ""),
            "product": product_code or "",
            "name": product_name or "",
            "duration": duration_env or duration_val,
            "days": duration_env or duration_val,
        }
        payload = urllib.parse.urlencode(payload_dict).encode("utf-8")

        headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        req = urllib.request.Request(api_url, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="ignore").strip()

        try:
            parsed = json.loads(body)
            if isinstance(parsed, dict):
                status = str(parsed.get("status", "")).lower()
                if status in ("error", "fail", "failed"):
                    msg = parsed.get("msg") or parsed.get("message") or "External API error"
                    raise RuntimeError(f"External Key API error: {msg}")

                for k in ("key", "license_key", "activation_key", "code", "serial", "token"):
                    val = parsed.get(k)
                    if isinstance(val, str) and val.strip():
                        return val.strip()

                data_obj = parsed.get("data")
                if isinstance(data_obj, str) and data_obj.strip():
                    return data_obj.strip()
                if isinstance(data_obj, dict):
                    for k in ("key", "license_key", "activation_key", "code", "serial", "token"):
                        val = data_obj.get(k)
                        if isinstance(val, str) and val.strip():
                            return val.strip()
                    for list_k in ("keys", "data", "items"):
                        arr = data_obj.get(list_k)
                        if isinstance(arr, list) and arr:
                            first = arr[0]
                            if isinstance(first, str) and first.strip():
                                return first.strip()
                            if isinstance(first, dict):
                                for k in ("key", "license_key", "code"):
                                    if isinstance(first.get(k), str) and first[k].strip():
                                        return first[k].strip()

                for list_k in ("keys", "data", "items"):
                    arr = parsed.get(list_k)
                    if isinstance(arr, list) and arr:
                        first = arr[0]
                        if isinstance(first, str) and first.strip():
                            return first.strip()
                        if isinstance(first, dict):
                            for k in ("key", "license_key", "code"):
                                if isinstance(first.get(k), str) and first[k].strip():
                                    return first[k].strip()
        except ValueError:
            pass

        if body and len(body) < 200 and "error" not in body.lower():
            return body
        raise RuntimeError("Invalid response from external Key API")

    stamp = int(time.time()) % 100000
    clean_code = re.sub(r"[^A-Z0-9]", "", (product_code or "RAJA").upper())[:8] or "RAJA"
    return f"{clean_code}-KEY-{stamp}-LIVE"