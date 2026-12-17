import json
from pathlib import Path
import os
import secrets
from datetime import timedelta
from functools import wraps
from flask import Flask, jsonify, render_template, request, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo.errors import DuplicateKeyError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "raja-store-secret-key-change-me")
app.permanent_session_lifetime = timedelta(days=30)

DEFAULT_PRODUCTS = [
    {
        "name": "PRIME HOOK NONROOT !!",
        "badge": "ONLINE • SAFE",
        "features": "Headshot,Location,Nonroot,Simple setup",
        "video_url": "",
        "plans": [
            ("1 Day", 40.0),
            ("3 Day", 80.0),
            ("7 Day", 140.0),
            ("10 Day", 210.0),
        ],
    },
    {
        "name": "INVISIBLE X ROOT !!",
        "badge": "ONLINE • SAFE",
        "features": "Streamer panel,Root hack,Main account safe,Easy method",
        "video_url": "",
        "plans": [
            ("1 Day", 50.0),
            ("7 Day", 160.0),
        ],
    },
    {
        "name": "DRIP CLIENT APKMOD !!",
        "badge": "ONLINE • SAFE",
        "features": "Headshot,Location,Safe,Simple method",
        "video_url": "",
        "plans": [
            ("1 Day", 35.0),
            ("7 Day", 120.0),
        ],
    },
]

DEFAULT_KEYS = [
    ("PRIME HOOK NONROOT !!", "1 Day", "RAJA-PRIME-1D-8841"),
    ("DRIP CLIENT APKMOD !!", "3 Day", "RAJA-DRIP-3D-5190"),
]



import json as _json
import urllib.request as _urlreq
import urllib.parse as _urlparse
import urllib.error as _urlerr

def _load_dotenv():
    env_file = Path(__file__).resolve().parent / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip("\"").strip("\x27")
            if k and k not in os.environ:
                os.environ[k] = v

_load_dotenv()
app.secret_key = os.environ.get("SECRET_KEY", app.secret_key)


# MongoDB database layer
from mongo_store import (
    db, client, users, products, orders, keys_stock,
    admin_logs, referral_rewards, site_settings, counters,
    next_id, transaction, ensure_indexes,
)


def _mongo_clean(document):
    if not document:
        return None
    result = dict(document)
    result.pop("_id", None)
    return result


def _mongo_user(user_id, session_db=None):
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return None
    return _mongo_clean(
        users.find_one({"id": uid}, session=session_db)
    )


def _mongo_settings(session_db=None):
    defaults = {
        "site_title": "RAJA KEY STORE",
        "headline": "RAJA KEY STORE SE SASTA KOI NHI",
        "banner_url": "/static/raja-banner.png",
        "reseller_upgrade_fee": "50",
        "reseller_discount_pct": "25",
    }
    for item in site_settings.find({}, session=session_db):
        defaults[str(item.get("k", ""))] = str(item.get("v", ""))
    return defaults


def _mongo_log_admin(admin_user, action, target="", details="", session_db=None):
    admin_logs.insert_one(
        {
            "id": next_id("admin_logs", session=session_db),
            "admin_username": str((admin_user or {}).get("username") or "admin"),
            "action": str(action),
            "target": str(target),
            "details": str(details),
        },
        session=session_db,
    )


def _mongo_new_document_id(collection_name, session_db=None):
    return next_id(collection_name, session=session_db)


def _fg_config():
    api_key = (os.environ.get("FAMGATEWAY_API_KEY") or "").strip()
    base_url = (os.environ.get("FAMGATEWAY_BASE_URL") or "https://famgateway.in").rstrip("/")
    create_url = (os.environ.get("FAMGATEWAY_CREATE_URL") or f"{base_url}/api/create-order").strip()
    status_url = (os.environ.get("FAMGATEWAY_STATUS_URL") or f"{base_url}/api/checkout-status.php").strip()
    return api_key, base_url, create_url, status_url

def _banti_config():
    api_url = (os.environ.get("NEW_PROVIDER_API_URL") or "").strip()
    api_key = (os.environ.get("NEW_PROVIDER_API_KEY") or "").strip()
    master_key = (os.environ.get("NEW_PROVIDER_MASTER_KEY") or "").strip()
    if not api_url or not api_key or not master_key:
        return None
    if not api_url.startswith("https://"):
        return None
    return api_url, api_key, master_key


def _banti_buy(product_id, duration, quantity, timeout=25):
    config = _banti_config()
    if not config:
        raise RuntimeError("Banti supplier configuration is incomplete or invalid.")

    api_url, api_key, master_key = config
    form_data = _urlparse.urlencode({
        "api_key": api_key,
        "action": "buy",
        "product_id": product_id,
        "duration": duration,
        "quantity": int(quantity),
    }).encode("utf-8")

    req = _urlreq.Request(
        api_url,
        data=form_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "x-master-key": master_key,
            "User-Agent": "RajaPanelStore/1.0",
        },
        method="POST",
    )

    with _urlreq.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(1024 * 1024).decode("utf-8", errors="replace")

    try:
        result = _json.loads(raw)
    except Exception:
        raise RuntimeError("Banti returned an unreadable response.")

    if not isinstance(result, dict):
        raise RuntimeError("Banti returned an invalid response format.")

    return result


def _http_post_json(url, payload, timeout=15, extra_headers=None):
    body = _json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Origin": "https://famgateway.in",
        "Referer": "https://famgateway.in/",
    }
    if extra_headers:
        headers.update(extra_headers)

    req = _urlreq.Request(
        url,
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with _urlreq.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return _json.loads(raw)
    except _urlerr.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP {e.code}: {error_body[:500]}"
        ) from None

def _http_get_json(url, timeout=15):
    req = _urlreq.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "RajaPanelStore/1.0",
        },
        method="GET",
    )
    with _urlreq.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return _json.loads(raw)

def _extract_order_fields(payload):
    data = payload.get("data") if isinstance(payload, dict) and isinstance(payload.get("data"), dict) else payload
    if not isinstance(data, dict):
        return {}
    order_id = str(
        data.get("order_id")
        or data.get("orderId")
        or data.get("id")
        or data.get("txn_id")
        or ""
    ).strip()
    qr_url = str(
        data.get("qr_url")
        or data.get("qr_image")
        or data.get("qr")
        or data.get("payment_qr")
        or ""
    ).strip()
    upi_intent = str(
        data.get("upi_intent")
        or data.get("upi_link")
        or data.get("intent")
        or data.get("upi_string")
        or ""
    ).strip()
    checkout_url = str(
        data.get("checkout_url")
        or data.get("payment_url")
        or data.get("url")
        or ""
    ).strip()
    pay_to = str(
        data.get("upi_id")
        or data.get("vpa")
        or data.get("payee_vpa")
        or data.get("pay_to")
        or ""
    ).strip()
    return {
        "order_id": order_id,
        "qr_url": qr_url,
        "upi_intent": upi_intent,
        "checkout_url": checkout_url,
        "pay_to": pay_to,
    }

def _is_gateway_paid(payload):
    if not isinstance(payload, dict):
        return False, "UNKNOWN", ""
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    raw_status = str(
        (isinstance(data, dict) and (data.get("status") or data.get("payment_status") or data.get("state")))
        or payload.get("status")
        or payload.get("payment_status")
        or ""
    ).strip().lower()
    is_paid_flag = bool(isinstance(data, dict) and data.get("is_paid") is True)
    utr = str((isinstance(data, dict) and (data.get("utr") or data.get("bank_utr") or data.get("txn_id"))) or "").strip()
    if is_paid_flag or raw_status in {"paid", "success", "completed", "captured", "settled"}:
        return True, (raw_status or "paid").upper(), utr
    if raw_status in {"expired", "failed", "cancelled", "canceled"}:
        return False, raw_status.upper(), utr
    return False, (raw_status or "PENDING").upper(), utr


def init_db():
    """Initialize MongoDB counters and indexes. Never seed duplicate data."""
    ensure_indexes()


def _is_admin(u):
    return bool(u and str(u.get("role") or "").lower() == "admin")


def _log_admin(conn, admin_user, action, target="", details=""):
    try:
        _mongo_log_admin(admin_user, action, target, details)
    except Exception as exc:
        app.logger.exception("MongoDB admin log failed: %s", exc)


def _get_settings(conn=None):
    try:
        return _mongo_settings()
    except Exception as exc:
        app.logger.exception("MongoDB settings read failed: %s", exc)
        return {
            "site_title": "RAJA KEY STORE",
            "headline": "RAJA KEY STORE SE SASTA KOI NHI",
            "banner_url": "/static/raja-banner.png",
            "reseller_upgrade_fee": "50",
            "reseller_discount_pct": "25",
        }


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    try:
        return _mongo_user(uid)
    except Exception as exc:
        app.logger.exception("MongoDB user lookup failed: %s", exc)
        return None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify({"ok": False, "error": "Authentication required"}), 401
        return fn(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def api_state():
    user = current_user()

    product_docs = list(products.find({}).sort("id", 1))
    product_list = []

    for raw in product_docs:
        d = _mongo_clean(raw)
        d["delivery_status"] = str(d.get("delivery_status") or "delivery").strip().lower()
        if d["delivery_status"] not in ("delivery", "stock_out"):
            d["delivery_status"] = "delivery"

        supplier_type = str(d.get("supplier_id") or "local").strip().lower()
        d["supplier_type"] = supplier_type
        if supplier_type == "banti":
            d["stock_managed"] = False
            d["available_stock"] = None
        else:
            d["stock_managed"] = True
            d["available_stock"] = keys_stock.count_documents({
                "product_name": d.get("name"),
                "plan": d.get("plan"),
                "assigned_to": None,
            })

        # Never expose private supplier mapping or supplier PID.
        d.pop("supplier_id", None)
        d.pop("supplier_product_id", None)
        d.pop("supplier_duration", None)

        raw_v = d.get("videos_json") or "[]"
        try:
            v_list = json.loads(raw_v) if isinstance(raw_v, str) else (raw_v or [])
            if not isinstance(v_list, list):
                v_list = []
        except Exception:
            v_list = []
        d["videos"] = [str(x).strip() for x in v_list if str(x).strip()]
        product_list.append(d)

    if not user:
        return jsonify({"ok": True, "user": None, "products": product_list})

    uid = int(user["id"])

    keys_list = [
        _mongo_clean(r)
        for r in keys_stock.find({"assigned_to": uid}).sort("id", -1)
    ]

    order_list = []
    for raw_order in orders.find({"user_id": uid}).sort("id", -1).limit(30):
        safe_order = _mongo_clean(raw_order) or {}
        for private_field in (
            "supplier_id",
            "supplier_product_id",
            "supplier_duration",
            "supplier_state",
            "supplier_order_id",
            "supplier_delivery_keys",
        ):
            safe_order.pop(private_field, None)
        order_list.append(safe_order)

    referred_users = list(users.find({"referred_by": uid}).sort("id", -1))
    referred_ids = [int(r["id"]) for r in referred_users]

    referral = {
        "total_referrals": len(referred_ids),
        "total_purchases": 0,
        "referred_spend": 0.0,
        "bonus": 0.0,
        "friends": [],
    }

    if referred_ids:
        purchase_match = {
            "user_id": {"$in": referred_ids},
            "order_type": "PURCHASE",
            "status": "COMPLETED",
        }

        stats = list(orders.aggregate([
            {"$match": purchase_match},
            {"$group": {
                "_id": None,
                "cnt": {"$sum": 1},
                "total": {"$sum": {"$ifNull": ["$amount", 0]}},
            }},
        ]))

        if stats:
            referral["total_purchases"] = int(stats[0].get("cnt", 0))
            referral["referred_spend"] = float(stats[0].get("total", 0) or 0)

        friends = []
        for friend in referred_users:
            friend_id = int(friend["id"])
            friend_stats = list(orders.aggregate([
                {"$match": {
                    "user_id": friend_id,
                    "order_type": "PURCHASE",
                    "status": "COMPLETED",
                }},
                {"$group": {
                    "_id": None,
                    "purchases": {"$sum": 1},
                    "spent": {"$sum": {"$ifNull": ["$amount", 0]}},
                }},
            ]))

            fs = friend_stats[0] if friend_stats else {}
            friends.append({
                "id": friend_id,
                "username": friend.get("username", ""),
                "created_at": friend.get("created_at"),
                "purchases": int(fs.get("purchases", 0)),
                "spent": float(fs.get("spent", 0) or 0),
            })

        referral["friends"] = friends

    bonus_stats = list(referral_rewards.aggregate([
        {"$match": {"referrer_id": uid}},
        {"$group": {
            "_id": None,
            "total": {"$sum": {"$ifNull": ["$amount", 0]}},
        }},
    ]))
    if bonus_stats:
        referral["bonus"] = float(bonus_stats[0].get("total", 0) or 0)

    safe_user = {k: v for k, v in user.items() if k != "password_hash"}

    return jsonify({
        "ok": True,
        "user": safe_user,
        "products": product_list,
        "keys": keys_list,
        "orders": order_list,
        "referral": referral,
    })


@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(force=True, silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    if len(username) < 3 or len(password) < 4:
        return jsonify({"ok": False, "error": "Username must be 3+ chars and password 4+ chars."}), 400

    if users.find_one({"username": username}, collation={"locale": "en", "strength": 2}):
        return jsonify({"ok": False, "error": "Username already exists."}), 400

    incoming_ref = str(data.get("ref") or data.get("referral_code") or "").strip()
    referrer = users.find_one({"referral_code": incoming_ref}) if incoming_ref else None
    referred_by = referrer.get("id") if referrer else None

    try:
        with transaction() as mongo_session:
            is_first = users.count_documents({}, session=mongo_session) == 0
            uid = _mongo_new_document_id("users", session_db=mongo_session)
            user_doc = {
                "id": uid,
                "username": username,
                "email": email,
                "password_hash": generate_password_hash(password),
                "role": "admin" if is_first else "user",
                "balance": 0.0,
                "referral_code": secrets.token_hex(4),
                "referred_by": referred_by,
            }
            users.insert_one(user_doc, session=mongo_session)

    except DuplicateKeyError:
        return jsonify({"ok": False, "error": "Username already exists."}), 400

    session.permanent = True
    session["user_id"] = uid
    return jsonify({"ok": True})


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(force=True, silent=True) or {}
    identifier = (data.get("username") or "").strip()
    password = data.get("password") or ""
    remember = bool(data.get("remember", True))

    row = users.find_one({
        "$or": [
            {"username": identifier},
            {"email": {"$regex": "^" + __import__("re").escape(identifier) + "$", "$options": "i"}}
        ]
    }, collation={"locale": "en", "strength": 2})

    if not row or not check_password_hash(row.get("password_hash", ""), password):
        return jsonify({"ok": False, "error": "Invalid username or password"}), 401

    session.permanent = remember
    session["user_id"] = row["id"]
    return jsonify({"ok": True})



@app.route("/auth/google")
def google_oauth_start():
    client_id = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    redirect_uri = os.environ.get("GOOGLE_REDIRECT_URI", "").strip()
    if not client_id or not redirect_uri:
        return "Google OAuth configuration missing.", 500

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    session["google_oauth_state"] = state
    session["google_oauth_nonce"] = nonce

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "prompt": "select_account",
    }
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + _urlparse.urlencode(params)
    return redirect(url)


@app.route("/auth/google/callback")
def google_oauth_callback():
    expected_state = session.pop("google_oauth_state", "")
    expected_nonce = session.pop("google_oauth_nonce", "")
    received_state = request.args.get("state", "")

    if not expected_state or not received_state or not secrets.compare_digest(expected_state, received_state):
        return "Google login state validation failed. Please try again.", 400

    if request.args.get("error"):
        return "Google login was cancelled or denied.", 400

    code = request.args.get("code", "")
    client_id = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    redirect_uri = os.environ.get("GOOGLE_REDIRECT_URI", "").strip()

    if not all((code, client_id, client_secret, redirect_uri, expected_nonce)):
        return "Google OAuth configuration or authorization code missing.", 400

    try:
        token_request = _urlreq.Request(
            "https://oauth2.googleapis.com/token",
            data=_urlparse.urlencode({
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            }).encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with _urlreq.urlopen(token_request, timeout=20) as response:
            token_data = _json.loads(response.read().decode())

        id_token = token_data.get("id_token")
        if not id_token:
            return "Google did not return an ID token.", 401

        from google.auth.transport.requests import Request as GoogleRequest
        from google.oauth2 import id_token as google_id_token

        identity = google_id_token.verify_oauth2_token(
            id_token,
            GoogleRequest(),
            audience=client_id,
        )

        if identity.get("email_verified") is not True:
            return "Google email is not verified.", 401
        if identity.get("nonce") != expected_nonce:
            return "Google login nonce validation failed.", 401

        email = str(identity.get("email", "")).strip().lower()
        google_sub = str(identity.get("sub", "")).strip()
        display_name = str(identity.get("name") or email.split("@")[0]).strip()
        if not email or not google_sub or "@" not in email:
            return "Google account information is incomplete.", 400

        import re
        email_pattern = "^" + re.escape(email) + "$"

        with transaction() as mongo_session:
            row = users.find_one(
                {"google_sub": google_sub},
                session=mongo_session,
            )

            email_owner = users.find_one(
                {"email": {"$regex": email_pattern, "$options": "i"}},
                session=mongo_session,
            )

            if row:
                if email_owner and email_owner["id"] != row["id"]:
                    return "This verified email belongs to another store account.", 409

                users.update_one(
                    {"id": row["id"]},
                    {"$set": {"email": email, "google_sub": google_sub}},
                    session=mongo_session,
                )
                uid = row["id"]

            elif email_owner:
                existing_sub = email_owner.get("google_sub")
                if existing_sub and existing_sub != google_sub:
                    return "This email is linked to another Google identity.", 409

                users.update_one(
                    {"id": email_owner["id"]},
                    {"$set": {"google_sub": google_sub}},
                    session=mongo_session,
                )
                uid = email_owner["id"]

            else:
                base_user = re.sub(r"[^A-Za-z0-9_]", "_", display_name.replace(" ", "_"))[:20]
                base_user = base_user or "google_user"
                username = base_user
                suffix = 1

                while users.find_one(
                    {"username": username},
                    collation={"locale": "en", "strength": 2},
                    session=mongo_session,
                ):
                    username = f"{base_user[:15]}_{suffix}"
                    suffix += 1

                is_first = users.count_documents({}, session=mongo_session) == 0
                uid = _mongo_new_document_id("users", session_db=mongo_session)

                users.insert_one({
                    "id": uid,
                    "username": username,
                    "email": email,
                    "google_sub": google_sub,
                    "password_hash": generate_password_hash(secrets.token_urlsafe(32)),
                    "role": "admin" if is_first else "user",
                    "balance": 0.0,
                    "referral_code": secrets.token_hex(4),
                    "referred_by": None,
                }, session=mongo_session)

        session.clear()
        session.permanent = True
        session["user_id"] = uid
        return redirect("/")

    except _urlerr.HTTPError:
        app.logger.exception("Google OAuth HTTP request failed")
        return "Google authentication could not be verified.", 502
    except Exception:
        app.logger.exception("Google OAuth callback failed")
        return "Google login failed. Please try again.", 500


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})



@app.route("/api/deposit/create", methods=["POST"])
@login_required
def api_deposit_create():
    user = current_user()
    data = request.get_json(force=True, silent=True) or {}
    purpose = str(data.get("purpose") or "DEPOSIT").upper()
    method = (data.get("method") or "UPI QR").strip()

    settings = _get_settings()
    fee = float(settings.get("reseller_upgrade_fee") or 50)

    role = str(user.get("role") or "user").lower()
    if purpose == "RESELLER_UPGRADE":
        if role in ("reseller", "admin"):
            return jsonify({"ok": False, "error": "Reseller access is already active."}), 400
        amount = fee
    else:
        purpose = "DEPOSIT"
        try:
            amount = float(data.get("amount") or 0)
        except (TypeError, ValueError):
            amount = 0.0
        if amount < 1:
            return jsonify({"ok": False, "error": "Minimum deposit is ₹1.00"}), 400

    api_key, base_url, create_url, _ = _fg_config()
    if not api_key or api_key == "YOUR_FAMGATEWAY_API_KEY":
        return jsonify({
            "ok": False,
            "error": "FAMGATEWAY_API_KEY is not configured in .env yet. Add your real FamGateway API key first."
        }), 400

    redirect_url = request.host_url.rstrip("/") + "/"
    payload = {
        "amount": round(amount, 2),
        "customer_name": user["username"],
        "redirect_url": redirect_url,
    }

    try:
        fg_resp = _http_post_json(
            create_url,
            payload,
            timeout=15,
            extra_headers={"X-Api-Key": api_key},
        )
    except Exception as e:
        return jsonify({"ok": False, "error": f"FamGateway create-order failed: {e}"}), 502

    info = _extract_order_fields(fg_resp)
    order_id = info.get("order_id") or ""
    if not order_id:
        msg = str(fg_resp.get("message") or fg_resp.get("error") or "No order_id returned by FamGateway")
        return jsonify({"ok": False, "error": msg}), 502

    try:
        with transaction() as mongo_session:
            local_order_id = _mongo_new_document_id("orders", session_db=mongo_session)
            orders.insert_one({
                "id": local_order_id,
                "user_id": int(user["id"]),
                "order_type": purpose,
                "title": f"FamGateway [{order_id}] ({method})",
                "amount": round(amount, 2),
                "status": "PENDING",
            }, session=mongo_session)
    except Exception:
        app.logger.exception("Could not save pending payment order")
        return jsonify({"ok": False, "error": "Payment order was created but could not be saved. Contact support before paying."}), 500

    pay_to_val = info.get("pay_to") or "raja2580@fam"
    import urllib.parse as _up
    built_upi = (
        info.get("upi_intent")
        or f"upi://pay?pa={_up.quote(pay_to_val)}&pn={_up.quote(user['username'] or 'RajaStore')}&am={round(amount, 2):.2f}&cu=INR&tn={_up.quote(order_id)}"
    )
    scannable_qr = info.get("qr_url") or f"https://api.qrserver.com/v1/create-qr-code/?size=260x260&margin=10&data={_up.quote(built_upi)}"

    return jsonify({
        "ok": True,
        "order_id": order_id,
        "amount": round(amount, 2),
        "method": method,
        "qr_url": scannable_qr,
        "upi_intent": built_upi,
        "checkout_url": info.get("checkout_url") or f"{base_url}/checkout/{order_id}",
        "pay_to": pay_to_val,
    })


@app.route("/api/deposit/verify", methods=["POST"])
@login_required
def api_deposit_verify():
    user = current_user()
    data = request.get_json(force=True, silent=True) or {}
    order_id = str(data.get("order_id") or "").strip()

    try:
        amount = float(data.get("amount") or 0)
    except (TypeError, ValueError):
        amount = 0.0

    if not order_id:
        return jsonify({"ok": False, "error": "Missing order_id"}), 400

    api_key, _, _, status_url = _fg_config()
    if not api_key or api_key == "YOUR_FAMGATEWAY_API_KEY":
        return jsonify({"ok": False, "error": "FAMGATEWAY_API_KEY is not configured in .env"}), 400

    sep = "&" if "?" in status_url else "?"
    q_url = f"{status_url}{sep}order_id={_urlparse.quote(order_id)}&api_key={_urlparse.quote(api_key)}"

    try:
        st_resp = _http_get_json(q_url, timeout=15)
    except Exception:
        try:
            st_resp = _http_post_json(status_url, {"api_key": api_key, "order_id": order_id}, timeout=15)
        except Exception as e:
            return jsonify({"ok": False, "paid": False, "status": "ERROR", "error": f"Status check failed: {e}"}), 502

    paid, st_label, utr = _is_gateway_paid(st_resp)
    if not paid:
        return jsonify({
            "ok": True,
            "paid": False,
            "status": st_label,
            "message": f"Payment status is {st_label}. Balance is NOT credited until payment is confirmed.",
        })

    # Read the amount reported by the gateway.
    gw_amt = 0.0
    if isinstance(st_resp, dict):
        d = st_resp.get("data") if isinstance(st_resp.get("data"), dict) else st_resp
        for k in ("amount", "paid_amount", "txn_amount"):
            if isinstance(d, dict) and d.get(k) is not None:
                try:
                    gw_amt = float(d.get(k))
                    break
                except (TypeError, ValueError):
                    pass

    import re as _re
    title_pattern = _re.escape(order_id)

    try:
        with transaction() as mongo_session:
            pending_row = orders.find_one(
                {
                    "user_id": int(user["id"]),
                    "title": {"$regex": title_pattern},
                },
                sort=[("id", -1)],
                session=mongo_session,
            )

            if not pending_row:
                return jsonify({"ok": False, "paid": False, "error": "Order not found for this account."}), 404

            order_type = str(pending_row.get("order_type") or "DEPOSIT").upper()

            if str(pending_row.get("status") or "").upper() == "COMPLETED":
                return jsonify({
                    "ok": True,
                    "paid": True,
                    "already_credited": True,
                    "upgraded": order_type == "RESELLER_UPGRADE",
                    "status": "COMPLETED",
                    "utr": utr,
                })

            if order_type == "RESELLER_UPGRADE":
                settings = _mongo_settings()
                fee = float(settings.get("reseller_upgrade_fee") or 50)

                if gw_amt <= 0 or abs(gw_amt - fee) > 0.009:
                    return jsonify({
                        "ok": False,
                        "paid": False,
                        "error": "Gateway did not confirm the exact reseller upgrade amount."
                    }), 400

                credit_amount = gw_amt
            else:
                credit_amount = gw_amt if gw_amt > 0 else float(pending_row.get("amount") or 0)

            if credit_amount <= 0:
                return jsonify({"ok": False, "paid": False, "error": "Invalid verified amount"}), 400

            title_final = (
                f"Reseller Upgrade [{order_id}]"
                if order_type == "RESELLER_UPGRADE"
                else f"Deposit [{order_id}]"
            )
            if utr:
                title_final += f" · UTR {utr}"

            order_update = orders.update_one(
                {"id": pending_row["id"], "status": {"$ne": "COMPLETED"}},
                {"$set": {
                    "status": "COMPLETED",
                    "amount": credit_amount,
                    "title": title_final,
                }},
                session=mongo_session,
            )

            if order_update.modified_count != 1:
                raise RuntimeError("Order status changed unexpectedly during payment verification.")

            user_update = users.update_one(
                {"id": int(user["id"])},
                {"$inc": {"balance": credit_amount}},
                session=mongo_session,
            )
            if user_update.matched_count != 1:
                raise RuntimeError("User account not found while crediting payment.")

            if order_type == "RESELLER_UPGRADE":
                users.update_one(
                    {
                        "id": int(user["id"]),
                        "role": {"$nin": ["admin", "reseller"]},
                    },
                    {"$set": {"role": "reseller"}},
                    session=mongo_session,
                )

    except Exception:
        app.logger.exception("MongoDB payment verification transaction failed")
        return jsonify({"ok": False, "paid": False, "error": "Payment verification could not be completed safely. Please contact support."}), 500

    return jsonify({
        "ok": True,
        "paid": True,
        "upgraded": order_type == "RESELLER_UPGRADE",
        "status": "COMPLETED",
        "credited": credit_amount,
        "utr": utr,
    })


@app.route("/api/deposit/credit", methods=["POST"])
@login_required
def api_deposit_credit():
    return jsonify({"ok": False, "error": "Direct wallet credit is disabled. Payment must be verified via famgateway.in."}), 403
def _api_buy_banti(user, product_name, plan, qty):
    if not _banti_config():
        return jsonify({
            "ok": False,
            "error": "Banti supplier configuration is incomplete."
        }), 503

    purchase_id = None
    total_price = 0.0
    supplier_pid = ""
    supplier_duration = ""

    try:
        with transaction() as mongo_session:
            prod = products.find_one(
                {"name": product_name, "plan": plan},
                session=mongo_session,
            )
            if not prod:
                return jsonify({"ok": False, "error": "Plan not found"}), 404

            if str(prod.get("delivery_status") or "delivery").strip().lower() == "stock_out":
                return jsonify({"ok": False, "error": "Stock out. This plan is currently unavailable."}), 409

            if str(prod.get("supplier_id") or "local").lower() != "banti":
                return jsonify({"ok": False, "error": "Supplier configuration changed. Please retry."}), 409

            supplier_pid = str(prod.get("supplier_product_id") or "").strip()
            supplier_duration = str(plan or "").strip()

            if not supplier_pid or not supplier_duration:
                return jsonify({"ok": False, "error": "Banti Product PID or Duration is missing."}), 400

            role = str(user.get("role") or "user").strip().lower()
            raw_user_price = prod.get("user_price")
            if raw_user_price is None:
                raw_user_price = prod.get("price", 0)

            raw_reseller_price = prod.get("reseller_price")
            if raw_reseller_price is None:
                raw_reseller_price = raw_user_price

            try:
                unit_price = float(
                    raw_reseller_price if role in ("reseller", "admin")
                    else raw_user_price
                )
            except (TypeError, ValueError):
                return jsonify({"ok": False, "error": "Invalid product price."}), 400

            if unit_price < 0:
                return jsonify({"ok": False, "error": "Invalid product price."}), 400

            total_price = round(unit_price * qty, 2)

            wallet_update = users.update_one(
                {"id": int(user["id"]), "balance": {"$gte": total_price}},
                {"$inc": {"balance": -total_price}},
                session=mongo_session,
            )
            if wallet_update.modified_count != 1:
                return jsonify({
                    "ok": False,
                    "error": "Insufficient wallet balance. Please deposit first."
                }), 400

            purchase_id = _mongo_new_document_id("orders", session_db=mongo_session)
            orders.insert_one({
                "id": purchase_id,
                "user_id": int(user["id"]),
                "order_type": "PURCHASE",
                "title": f"{product_name} ({plan} x{qty})",
                "amount": total_price,
                "status": "PENDING",
                "supplier_id": "banti",
                "supplier_product_id": supplier_pid,
                "supplier_duration": supplier_duration,
                "supplier_state": "REQUESTED",
                "quantity": qty,
            }, session=mongo_session)

    except Exception:
        app.logger.exception("Banti pending order creation failed")
        return jsonify({
            "ok": False,
            "error": "Could not create supplier order. Please check your wallet and order history."
        }), 500

    try:
        response = _banti_buy(supplier_pid, supplier_duration, qty)
    except Exception:
        app.logger.warning("Banti API request failed; order remains pending for review.")
        try:
            orders.update_one(
                {"id": purchase_id, "status": "PENDING"},
                {"$set": {"supplier_state": "REQUEST_FAILED_REVIEW"}},
            )
        except Exception:
            app.logger.exception("Could not update Banti order review state")

        return jsonify({
            "ok": True,
            "pending": True,
            "order_id": purchase_id,
            "message": "Your order is pending supplier confirmation. Please contact support before placing another order."
        })

    raw_keys = response.get("keys")
    if not isinstance(raw_keys, list) and qty == 1:
        single_key = response.get("key")
        raw_keys = [single_key] if isinstance(single_key, str) else []

    valid_keys = (
        isinstance(raw_keys, list)
        and len(raw_keys) == qty
        and all(isinstance(k, str) and k.strip() for k in raw_keys)
    )

    if not valid_keys:
        app.logger.warning("Banti response did not contain the requested number of valid keys.")
        try:
            orders.update_one(
                {"id": purchase_id, "status": "PENDING"},
                {"$set": {"supplier_state": "RESPONSE_REVIEW"}},
            )
        except Exception:
            app.logger.exception("Could not update Banti response review state")

        return jsonify({
            "ok": True,
            "pending": True,
            "order_id": purchase_id,
            "message": "Your order is awaiting supplier verification. Please check Order History before placing another order."
        })

    valid_keys = [k.strip() for k in raw_keys]
    supplier_order_id = response.get("order_id") or response.get("id")

    try:
        saved = orders.update_one(
            {"id": purchase_id, "status": "PENDING"},
            {"$set": {
                "supplier_state": "KEYS_RECEIVED",
                "supplier_delivery_keys": valid_keys,
                "supplier_order_id": str(supplier_order_id)[:150] if supplier_order_id is not None else "",
            }},
        )
        if saved.modified_count != 1:
            raise RuntimeError("Pending order could not be updated after supplier response.")

        assigned = []
        with transaction() as mongo_session:
            order_row = orders.find_one(
                {"id": purchase_id, "status": "PENDING", "supplier_state": "KEYS_RECEIVED"},
                session=mongo_session,
            )
            if not order_row:
                raise RuntimeError("Supplier order is not ready for delivery.")

            for key_code in valid_keys:
                key_id = _mongo_new_document_id("keys_stock", session_db=mongo_session)
                keys_stock.insert_one({
                    "id": key_id,
                    "product_name": product_name,
                    "plan": plan,
                    "license_key": key_code,
                    "assigned_to": int(user["id"]),
                }, session=mongo_session)
                assigned.append(key_code)

            completed = orders.update_one(
                {"id": purchase_id, "status": "PENDING", "supplier_state": "KEYS_RECEIVED"},
                {"$set": {
                    "status": "COMPLETED",
                    "supplier_state": "DELIVERED",
                }},
                session=mongo_session,
            )
            if completed.modified_count != 1:
                raise RuntimeError("Supplier order completion update failed.")

            referred_row = users.find_one(
                {"id": int(user["id"])},
                {"referred_by": 1},
                session=mongo_session,
            )
            referrer_id = referred_row.get("referred_by") if referred_row else None

            if referrer_id and int(referrer_id) != int(user["id"]):
                reward_result = referral_rewards.update_one(
                    {"referred_user_id": int(user["id"])},
                    {"$setOnInsert": {
                        "referrer_id": int(referrer_id),
                        "referred_user_id": int(user["id"]),
                        "amount": 10.0,
                    }},
                    upsert=True,
                    session=mongo_session,
                )

                if reward_result.upserted_id is not None:
                    referrer_update = users.update_one(
                        {"id": int(referrer_id)},
                        {"$inc": {"balance": 10.0}},
                        session=mongo_session,
                    )

                    if referrer_update.matched_count == 1:
                        bonus_id = _mongo_new_document_id("orders", session_db=mongo_session)
                        orders.insert_one({
                            "id": bonus_id,
                            "user_id": int(referrer_id),
                            "order_type": "REFERRAL_BONUS",
                            "title": f"Referral bonus from user #{user['id']}",
                            "amount": 10.0,
                            "status": "COMPLETED",
                        }, session=mongo_session)

        return jsonify({"ok": True, "keys": assigned})

    except Exception:
        app.logger.exception("Banti keys received but delivery finalization needs review.")
        return jsonify({
            "ok": True,
            "pending": True,
            "order_id": purchase_id,
            "message": "Supplier response was received. Delivery is awaiting review. Please do not place this order again."
        })


@app.route("/api/buy", methods=["POST"])
@login_required
def api_buy():
    user = current_user()
    data = request.get_json(force=True, silent=True) or {}
    product_name = (data.get("product_name") or "").strip()
    plan = (data.get("plan") or "").strip()

    try:
        qty = max(1, min(100, int(data.get("qty") or 1)))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid quantity."}), 400

    route_product = products.find_one(
        {"name": product_name, "plan": plan},
        {"supplier_id": 1, "delivery_status": 1},
    )
    if route_product:
        if str(route_product.get("delivery_status") or "delivery").strip().lower() == "stock_out":
            return jsonify({"ok": False, "error": "Stock out. This plan is currently unavailable."}), 409
        route_supplier = str(route_product.get("supplier_id") or "local").strip().lower()
        if route_supplier == "banti":
            return _api_buy_banti(user, product_name, plan, qty)
        if route_supplier != "local":
            return jsonify({
                "ok": False,
                "error": "This product supplier is not configured yet."
            }), 409

    assigned = []
    total_price = 0.0

    try:
        with transaction() as mongo_session:
            prod = products.find_one(
                {"name": product_name, "plan": plan},
                session=mongo_session,
            )
            if not prod:
                return jsonify({"ok": False, "error": "Plan not found"}), 404

            if str(prod.get("delivery_status") or "delivery").strip().lower() == "stock_out":
                return jsonify({"ok": False, "error": "Stock out. This plan is currently unavailable."}), 409

            current_supplier = str(prod.get("supplier_id") or "local").strip().lower()
            if current_supplier != "local":
                return jsonify({
                    "ok": False,
                    "error": "Product supplier changed. Please retry your purchase."
                }), 409

            u_role = str(user.get("role") or "user").strip().lower()
            raw_user_p = prod.get("user_price")
            if raw_user_p is None:
                raw_user_p = prod.get("price", 0)

            raw_res_p = prod.get("reseller_price")
            if raw_res_p is None:
                raw_res_p = raw_user_p

            try:
                unit_price = float(raw_res_p if u_role in ("reseller", "admin") else raw_user_p)
            except (TypeError, ValueError):
                return jsonify({"ok": False, "error": "Invalid product price."}), 400

            if unit_price < 0:
                return jsonify({"ok": False, "error": "Invalid product price."}), 400

            total_price = round(unit_price * qty, 2)

            available_stock = keys_stock.count_documents(
                {
                    "product_name": product_name,
                    "plan": plan,
                    "assigned_to": None,
                },
                session=mongo_session,
            )
            if available_stock < qty:
                return jsonify({
                    "ok": False,
                    "error": f"Stock out. Available quantity: {available_stock}."
                }), 409

            wallet_update = users.update_one(
                {"id": int(user["id"]), "balance": {"$gte": total_price}},
                {"$inc": {"balance": -total_price}},
                session=mongo_session,
            )
            if wallet_update.modified_count != 1:
                return jsonify({
                    "ok": False,
                    "error": "Insufficient wallet balance. Please deposit first."
                }), 400

            for _ in range(qty):
                stock_row = keys_stock.find_one_and_update(
                    {
                        "product_name": product_name,
                        "plan": plan,
                        "assigned_to": None,
                    },
                    {"$set": {"assigned_to": int(user["id"])}},
                    sort=[("id", 1)],
                    session=mongo_session,
                )

                if not stock_row:
                    raise RuntimeError(
                        "Stock changed during purchase; transaction must roll back."
                    )
                assigned.append(stock_row["license_key"])

            purchase_id = _mongo_new_document_id("orders", session_db=mongo_session)
            orders.insert_one({
                "id": purchase_id,
                "user_id": int(user["id"]),
                "order_type": "PURCHASE",
                "title": f"{product_name} ({plan} x{qty})",
                "amount": total_price,
                "status": "COMPLETED",
            }, session=mongo_session)

            referred_row = users.find_one(
                {"id": int(user["id"])},
                {"referred_by": 1},
                session=mongo_session,
            )
            referrer_id = referred_row.get("referred_by") if referred_row else None

            if referrer_id and int(referrer_id) != int(user["id"]):
                reward_result = referral_rewards.update_one(
                    {"referred_user_id": int(user["id"])},
                    {"$setOnInsert": {
                        "referrer_id": int(referrer_id),
                        "referred_user_id": int(user["id"]),
                        "amount": 10.0,
                    }},
                    upsert=True,
                    session=mongo_session,
                )

                if reward_result.upserted_id is not None:
                    referrer_update = users.update_one(
                        {"id": int(referrer_id)},
                        {"$inc": {"balance": 10.0}},
                        session=mongo_session,
                    )

                    if referrer_update.matched_count == 1:
                        bonus_id = _mongo_new_document_id("orders", session_db=mongo_session)
                        orders.insert_one({
                            "id": bonus_id,
                            "user_id": int(referrer_id),
                            "order_type": "REFERRAL_BONUS",
                            "title": f"Referral bonus from user #{user['id']}",
                            "amount": 10.0,
                            "status": "COMPLETED",
                        }, session=mongo_session)

    except Exception:
        app.logger.exception("MongoDB purchase transaction failed")
        return jsonify({
            "ok": False,
            "error": "Purchase could not be completed. No partial purchase should be applied. Please try again."
        }), 500

    return jsonify({"ok": True, "keys": assigned})


@app.route("/api/password", methods=["POST"])
@login_required
def api_password():
    user = current_user()
    data = request.get_json(force=True, silent=True) or {}
    cur_pw = data.get("current_password") or ""
    new_pw = data.get("new_password") or ""

    if len(new_pw) < 6:
        return jsonify({"ok": False, "error": "New password must be at least 6 characters."}), 400

    row = users.find_one(
        {"id": int(user["id"])},
        {"password_hash": 1},
    )

    if not row or not check_password_hash(row.get("password_hash", ""), cur_pw):
        return jsonify({"ok": False, "error": "Current password is incorrect."}), 400

    result = users.update_one(
        {"id": int(user["id"]), "password_hash": row["password_hash"]},
        {"$set": {"password_hash": generate_password_hash(new_pw)}},
    )

    if result.modified_count != 1:
        return jsonify({"ok": False, "error": "Password update failed. Please try again."}), 409

    return jsonify({"ok": True})


@app.route("/api/admin/add-product", methods=["POST"])
@login_required
def api_admin_add_product():
    user = current_user()
    if user.get("role") != "admin":
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(force=True, silent=True) or {}
    name = (data.get("name") or "").strip()
    plan = (data.get("plan") or "1 Day").strip()
    features = (data.get("features") or "Headshot,Location,Nonroot,Simple setup").strip()
    badge = (data.get("badge") or "ONLINE • SAFE").strip()

    try:
        price = float(data.get("price") or 0)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Product name and valid price required."}), 400

    if not name or price <= 0:
        return jsonify({"ok": False, "error": "Product name and valid price required."}), 400

    try:
        product_id = _mongo_new_document_id("products")
        products.insert_one({
            "id": product_id,
            "name": name,
            "plan": plan,
            "price": price,
            "badge": badge,
            "features": features,
            "video_url": "",
        })
    except Exception:
        app.logger.exception("MongoDB add-product failed")
        return jsonify({"ok": False, "error": "Product could not be added."}), 500

    return jsonify({"ok": True})


init_db()


@app.route("/api/admin/overview", methods=["GET"])
def api_admin_overview():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    try:
        settings = _get_settings()

        user_list = [
            _mongo_clean(doc)
            for doc in users.find(
                {},
                {
                    "_id": 0,
                    "id": 1,
                    "username": 1,
                    "email": 1,
                    "role": 1,
                    "balance": 1,
                    "created_at": 1,
                },
            ).sort("id", -1)
        ]

        log_list = [
            _mongo_clean(doc)
            for doc in admin_logs.find({}).sort("id", -1).limit(100)
        ]

        product_list = [
            _mongo_clean(doc)
            for doc in products.find({}).sort("id", -1)
        ]

        return jsonify({
            "ok": True,
            "settings": settings,
            "users": user_list,
            "logs": log_list,
            "products": product_list,
        })

    except Exception:
        app.logger.exception("MongoDB admin overview failed")
        return jsonify({"ok": False, "error": "Could not load admin overview."}), 500


@app.route("/api/admin/settings", methods=["POST"])
def api_admin_settings():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    allowed = [
        "site_title",
        "headline",
        "banner_url",
        "reseller_upgrade_fee",
        "reseller_discount_pct",
    ]
    changed = []

    try:
        with transaction() as mongo_session:
            for k in allowed:
                if k in data and data[k] is not None:
                    val = str(data[k]).strip()
                    site_settings.update_one(
                        {"k": k},
                        {"$set": {"v": val}},
                        upsert=True,
                        session=mongo_session,
                    )
                    changed.append(f"{k}={val}")

            if changed:
                _mongo_log_admin(
                    u,
                    "UPDATE_SETTINGS",
                    "site_settings",
                    ", ".join(changed),
                    session_db=mongo_session,
                )

        settings = _get_settings()
        return jsonify({"ok": True, "settings": settings})

    except Exception:
        app.logger.exception("MongoDB admin settings update failed")
        return jsonify({"ok": False, "error": "Settings update failed."}), 500


@app.route("/api/admin/user-update", methods=["POST"])
def api_admin_user_update():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    try:
        target_uid = int(data.get("user_id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid user ID"}), 400

    role = str(data.get("role") or "").strip().lower()
    delta = data.get("balance_delta")
    set_bal = data.get("set_balance")

    try:
        with transaction() as mongo_session:
            row = users.find_one(
                {"id": target_uid},
                {"id": 1, "username": 1, "role": 1, "balance": 1},
                session=mongo_session,
            )
            if not row:
                return jsonify({"ok": False, "error": "User not found"}), 404

            summary = []
            changes = {}

            if role in ("user", "reseller", "admin"):
                changes["role"] = role
                summary.append(f"role->{role}")

            if set_bal is not None and str(set_bal).strip() != "":
                nb = round(float(set_bal), 2)
                changes["balance"] = nb
                summary.append(f"balance={nb}")
            elif delta is not None and str(delta).strip() != "":
                amount_delta = float(delta)
                nb = round(float(row.get("balance") or 0) + amount_delta, 2)
                changes["balance"] = nb
                summary.append(f"delta={amount_delta:+.2f}->bal={nb}")

            if changes:
                users.update_one(
                    {"id": target_uid},
                    {"$set": changes},
                    session=mongo_session,
                )

            _mongo_log_admin(
                u,
                "EDIT_USER",
                f"user#{row['id']}({row.get('username', '')})",
                ", ".join(summary),
                session_db=mongo_session,
            )

        return jsonify({"ok": True})

    except (TypeError, ValueError, OverflowError):
        return jsonify({"ok": False, "error": "Invalid balance value"}), 400
    except Exception:
        app.logger.exception("MongoDB admin user update failed")
        return jsonify({"ok": False, "error": "User update failed."}), 500


def _ensure_product_media_columns(conn=None):
    """MongoDB documents do not require SQLite-style schema migrations."""
    return None


def _parse_videos_input(raw):
    import json
    if isinstance(raw, list):
        items = [str(x).strip() for x in raw if str(x).strip()]
    else:
        txt = str(raw or "").strip()
        if not txt:
            return []
        if txt.startswith("["):
            try:
                arr = json.loads(txt)
                items = [str(x).strip() for x in arr if str(x).strip()]
            except Exception:
                items = [line.strip() for line in txt.splitlines() if line.strip()]
        else:
            items = [line.strip() for line in txt.splitlines() if line.strip()]
    seen = []
    for u in items:
        if u not in seen:
            seen.append(u)
    return seen


@app.route("/api/admin/upload-video", methods=["POST"])
def api_admin_upload_video():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    f = request.files.get("video") or request.files.get("file")
    if not f or not f.filename:
        return jsonify({"ok": False, "error": "No video file provided"}), 400

    import os, uuid, json as _json
    from werkzeug.utils import secure_filename

    ext = os.path.splitext(secure_filename(f.filename))[1].lower()
    allowed = {
        ".mp4", ".webm", ".mov", ".mkv", ".m4v", ".3gp",
        ".png", ".jpg", ".jpeg", ".webp", ".gif",
    }
    if ext not in allowed:
        ext = ".mp4"

    out_dir = Path("static/uploads/videos")
    out_dir.mkdir(parents=True, exist_ok=True)

    fname = f"{uuid.uuid4().hex}{ext}"
    f.save(out_dir / fname)
    url = f"/static/uploads/videos/{fname}"

    prod_name = (request.form.get("product_name") or "").strip()
    if prod_name:
        try:
            for prod in products.find({"name": prod_name}):
                try:
                    current = _json.loads(prod.get("videos_json") or "[]")
                    if not isinstance(current, list):
                        current = []
                except Exception:
                    current = []

                if url not in current:
                    current.append(url)

                products.update_one(
                    {"id": prod["id"]},
                    {"$set": {"videos_json": _json.dumps(current)}},
                )
        except Exception:
            app.logger.exception("MongoDB product video update failed")
            return jsonify({
                "ok": False,
                "error": "Video uploaded, but product video list could not be updated.",
                "url": url,
                "filename": fname,
            }), 500

    return jsonify({"ok": True, "url": url, "filename": fname})


def _mongo_safe_val(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v)
    return v

@app.route("/api/admin/product-save", methods=["POST"])
def api_admin_product_save():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Product name required"}), 400

    try:
        dur_val = str(data.get("duration") or data.get("plan") or "1 Day").strip()
        user_price = float(
            data.get("user_price")
            if data.get("user_price") is not None
            else (data.get("price") or 0)
        )
        reseller_price = float(
            data.get("reseller_price")
            if data.get("reseller_price") is not None
            else user_price
        )

        payload = {
            "name": name,
            "plan": dur_val,
            "price": user_price,
            "user_price": user_price,
            "reseller_price": reseller_price,
        }

        if "delivery_status" in data:
            delivery_status = str(data.get("delivery_status") or "").strip().lower()
            if delivery_status not in ("delivery", "stock_out"):
                return jsonify({"ok": False, "error": "Invalid plan availability status."}), 400
            payload["delivery_status"] = delivery_status

        # Supplier is shared by every duration plan with the same product name.
        requested_supplier = None
        requested_supplier_pid = ""

        if "supplier_id" in data:
            requested_supplier = str(data.get("supplier_id") or "local").strip().lower()
            if requested_supplier not in ("local", "banti"):
                return jsonify({"ok": False, "error": "Unsupported supplier"}), 400

            requested_supplier_pid = str(data.get("supplier_product_id") or "").strip()
            if len(requested_supplier_pid) > 150:
                return jsonify({"ok": False, "error": "Supplier PID is too long"}), 400

        allowed_fields = (
            "badge", "features", "video_url",
            "videos_json", "setup_url", "feedback_url",
        )
        for field in allowed_fields:
            if field in data and data[field] is not None:
                payload[field] = _mongo_safe_val(data[field])

        if "videos" in data or "videos_text" in data:
            raw_videos = data.get("videos") if "videos" in data else data.get("videos_text", "")
            if isinstance(raw_videos, list):
                video_list = [str(x).strip() for x in raw_videos if str(x).strip()]
            else:
                video_list = [
                    line.strip()
                    for line in str(raw_videos or "").splitlines()
                    if line.strip()
                ]
            payload["videos_json"] = json.dumps(video_list)

        if "setup_url" in data:
            payload["setup_url"] = str(data.get("setup_url") or "").strip()
        if "feedback_url" in data:
            payload["feedback_url"] = str(data.get("feedback_url") or "").strip()

        pid = data.get("id")
        if pid not in (None, ""):
            target_pid = int(pid)
            history_action = "EDIT_PRODUCT"
        else:
            target_pid = None
            history_action = "ADD_PRODUCT"

        with transaction() as mongo_session:
            same_name_rows = list(products.find(
                {"name": name},
                {"id": 1, "supplier_id": 1, "supplier_product_id": 1},
                session=mongo_session,
            ))

            existing_suppliers = {
                str(row.get("supplier_id") or "local").strip().lower()
                for row in same_name_rows
            }

            if len(existing_suppliers) > 1:
                return jsonify({
                    "ok": False,
                    "error": "This product has conflicting supplier settings. Fix its plans first."
                }), 409

            group_supplier = next(iter(existing_suppliers)) if existing_suppliers else None
            effective_supplier = requested_supplier if requested_supplier is not None else (group_supplier or "local")

            if effective_supplier not in ("local", "banti"):
                return jsonify({"ok": False, "error": "Unsupported supplier"}), 400

            if group_supplier and requested_supplier is not None and requested_supplier != group_supplier:
                return jsonify({
                    "ok": False,
                    "error": "All duration plans of this product must use the same supplier."
                }), 409

            existing_pids = {
                str(row.get("supplier_product_id") or "").strip()
                for row in same_name_rows
                if str(row.get("supplier_id") or "local").strip().lower() == "banti"
                and str(row.get("supplier_product_id") or "").strip()
            }

            if len(existing_pids) > 1:
                return jsonify({
                    "ok": False,
                    "error": "This product already has conflicting Banti PIDs."
                }), 409

            shared_pid = next(iter(existing_pids)) if existing_pids else ""

            if effective_supplier == "banti":
                if requested_supplier_pid and shared_pid and requested_supplier_pid != shared_pid:
                    return jsonify({
                        "ok": False,
                        "error": "This product already has a different Banti PID. Update all plans together."
                    }), 409

                shared_pid = requested_supplier_pid or shared_pid
                if not shared_pid:
                    return jsonify({
                        "ok": False,
                        "error": "Banti Supplier PID is required for a new product."
                    }), 400
            else:
                shared_pid = ""

            payload["supplier_id"] = effective_supplier
            payload["supplier_product_id"] = shared_pid
            payload["supplier_duration"] = ""

            if target_pid is not None:
                existing = products.find_one({"id": target_pid}, session=mongo_session)
                if not existing:
                    return jsonify({"ok": False, "error": "Product not found"}), 404
                products.update_one(
                    {"id": target_pid},
                    {"$set": payload},
                    session=mongo_session,
                )
            else:
                target_pid = _mongo_new_document_id("products", mongo_session)
                new_product = {
                    "id": target_pid,
                    "badge": "ONLINE • SAFE",
                    "features": "Headshot,Location,Nonroot,Simple setup",
                    "video_url": "",
                    "videos_json": "[]",
                    "setup_url": "",
                    "feedback_url": "",
                    "supplier_id": effective_supplier,
                    "supplier_product_id": shared_pid,
                    "supplier_duration": "",
                    "delivery_status": "delivery",
                }
                new_product.update(payload)
                products.insert_one(new_product, session=mongo_session)

            products.update_many(
                {"name": name},
                {"$set": {
                    "supplier_id": effective_supplier,
                    "supplier_product_id": shared_pid,
                    "supplier_duration": "",
                }},
                session=mongo_session,
            )

            saved_row = products.find_one(
                {"id": target_pid}, session=mongo_session
            )
            product_snapshot = _mongo_clean(saved_row) or dict(payload)

            try:
                product_snapshot["videos"] = json.loads(
                    product_snapshot.get("videos_json") or "[]"
                )
            except Exception:
                product_snapshot["videos"] = []

            product_snapshot["duration"] = (
                product_snapshot.get("plan") or dur_val
            )

            history_details = json.dumps(
                {"product_id": target_pid, "product": product_snapshot},
                ensure_ascii=False,
                default=str,
            )
            _mongo_log_admin(
                u,
                history_action,
                f"prod#{target_pid}({name})",
                history_details,
                session_db=mongo_session,
            )

        return jsonify({"ok": True, "id": target_pid})

    except Exception as e:
        app.logger.exception("MongoDB product save failed")
        return jsonify({"ok": False, "error": str(e)}), 400


@app.route("/api/admin/product-video", methods=["POST"])
def api_admin_product_video():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    prod_name = str(data.get("product_name") or "").strip()
    action = str(data.get("action") or "").strip().lower()
    new_url = str(data.get("url") or "").strip()

    try:
        idx = int(data.get("index", -1))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid video index"}), 400

    if not prod_name or action not in ("delete", "replace") or idx < 0:
        return jsonify({"ok": False, "error": "Invalid video action payload"}), 400
    if action == "replace" and not new_url:
        return jsonify({"ok": False, "error": "Video URL required"}), 400

    updated = 0
    try:
        with transaction() as mongo_session:
            rows = list(products.find(
                {"name": prod_name},
                {"id": 1, "videos_json": 1},
                session=mongo_session,
            ))

            for row in rows:
                try:
                    vids = json.loads(row.get("videos_json") or "[]")
                    if not isinstance(vids, list):
                        vids = []
                except Exception:
                    vids = []

                if idx >= len(vids):
                    continue

                if action == "delete":
                    vids.pop(idx)
                else:
                    vids[idx] = new_url

                result = products.update_one(
                    {"id": row["id"]},
                    {"$set": {"videos_json": json.dumps(vids)}},
                    session=mongo_session,
                )
                updated += result.modified_count

        return jsonify({"ok": True, "updated": updated})

    except Exception as e:
        app.logger.exception("MongoDB product video update failed")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/admin/product-delete", methods=["POST"])
def api_admin_product_delete():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    try:
        pid = int(data.get("id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid product ID"}), 400

    try:
        with transaction() as mongo_session:
            deleted_row = products.find_one(
                {"id": pid}, session=mongo_session
            )
            if not deleted_row:
                return jsonify({"ok": False, "error": "Product not found"}), 404

            snapshot = _mongo_clean(deleted_row) or {}
            try:
                snapshot["videos"] = json.loads(
                    snapshot.get("videos_json") or "[]"
                )
            except Exception:
                snapshot["videos"] = []

            snapshot["duration"] = snapshot.get("plan") or ""

            details = json.dumps(
                {"product_id": pid, "product": snapshot},
                ensure_ascii=False,
                default=str,
            )

            result = products.delete_one(
                {"id": pid}, session=mongo_session
            )
            if result.deleted_count != 1:
                raise RuntimeError("Product delete did not complete")

            _mongo_log_admin(
                u,
                "DELETE_PRODUCT",
                f"prod#{pid}",
                details,
                session_db=mongo_session,
            )

        return jsonify({"ok": True})

    except Exception as e:
        app.logger.exception("MongoDB product delete failed")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/admin/upload-keys", methods=["POST"])
def api_admin_upload_keys():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    product_name = str(data.get("product_name") or "").strip()
    duration = str(data.get("duration") or "1 Day").strip()
    raw_keys = str(data.get("keys_text") or "").strip()

    if not product_name:
        return jsonify({"ok": False, "error": "Product name required"}), 400

    linked_product = products.find_one({
        "name": product_name,
        "plan": duration,
    }, {"supplier_id": 1})

    if linked_product and str(linked_product.get("supplier_id") or "local").lower() == "banti":
        return jsonify({
            "ok": False,
            "error": "This product uses Banti Supplier. Local key upload is disabled."
        }), 400

    lines = [line.strip() for line in raw_keys.splitlines() if line.strip()]
    if not lines:
        return jsonify({
            "ok": False,
            "error": "Please enter at least one license key."
        }), 400

    try:
        with transaction() as mongo_session:
            inserted = 0
            for key_code in lines:
                keys_stock.insert_one(
                    {
                        "id": _mongo_new_document_id("keys_stock", mongo_session),
                        "product_name": product_name,
                        "plan": duration,
                        "license_key": key_code,
                        "assigned_to": None,
                    },
                    session=mongo_session,
                )
                inserted += 1

            _mongo_log_admin(
                u,
                "UPLOAD_KEYS",
                product_name,
                f"duration={duration}, count={inserted}",
                session_db=mongo_session,
            )

        return jsonify({"ok": True, "count": inserted})

    except Exception as e:
        app.logger.exception("MongoDB license-key upload failed")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/admin/orders", methods=["GET"])
def api_admin_orders():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    try:
        rows = list(
            orders.find().sort("id", -1).limit(50)
        )
        result = []
        for row in rows:
            item = _mongo_clean(row) or {}
            supplier_keys = item.pop("supplier_delivery_keys", []) or []
            item["supplier_key_count"] = len(supplier_keys) if isinstance(supplier_keys, (list, tuple)) else 0
            item["_table"] = "orders"
            result.append(item)

        return jsonify({"ok": True, "orders": result})

    except Exception as e:
        app.logger.exception("MongoDB admin orders read failed")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/admin/edit-purchase", methods=["POST"])
def api_admin_edit_purchase():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    try:
        oid = int(data.get("id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid order ID"}), 400

    allowed = {
        "title", "amount", "quantity", "status", "supplier_id",
        "supplier_product_id", "supplier_duration", "supplier_state",
        "supplier_order_id", "created_at", "admin_note",
    }
    changes = {}

    for field in allowed:
        if field not in data:
            continue

        value = data.get(field)

        if field == "title":
            value = str(value or "").strip()
            if not value or len(value) > 300:
                return jsonify({"ok": False, "error": "Title must be 1-300 characters."}), 400

        elif field == "amount":
            try:
                value = float(value)
            except (TypeError, ValueError):
                return jsonify({"ok": False, "error": "Invalid amount."}), 400
            if value != value or value < 0 or value > 1000000000:
                return jsonify({"ok": False, "error": "Amount is out of range."}), 400
            value = round(value, 2)

        elif field == "quantity":
            try:
                value = int(value)
            except (TypeError, ValueError):
                return jsonify({"ok": False, "error": "Invalid quantity."}), 400
            if value < 1 or value > 10000:
                return jsonify({"ok": False, "error": "Invalid quantity."}), 400

        elif field == "status":
            value = str(value or "").strip().upper()
            if value not in ("PENDING", "COMPLETED", "FAILED", "CANCELLED"):
                return jsonify({"ok": False, "error": "Unsupported status."}), 400

        elif field == "supplier_id":
            value = str(value or "local").strip().lower()
            if value not in ("local", "banti"):
                return jsonify({"ok": False, "error": "Unsupported supplier."}), 400

        else:
            value = str(value or "").strip()
            limits = {
                "supplier_product_id": 150,
                "supplier_duration": 100,
                "supplier_state": 100,
                "supplier_order_id": 150,
                "created_at": 80,
                "admin_note": 1000,
            }
            if len(value) > limits[field]:
                return jsonify({"ok": False, "error": f"{field} is too long."}), 400

        changes[field] = value

    if not changes:
        return jsonify({"ok": False, "error": "No editable fields supplied."}), 400

    try:
        with transaction() as mongo_session:
            row = orders.find_one({"id": oid}, session=mongo_session)

            if not row or str(row.get("order_type") or "").upper() != "PURCHASE":
                return jsonify({"ok": False, "error": "Purchase order not found."}), 404

            old_status = str(row.get("status") or "").upper()
            new_status = str(changes.get("status", old_status)).upper()
            if new_status != old_status and (
                old_status == "COMPLETED" or new_status == "COMPLETED"
            ):
                return jsonify({
                    "ok": False,
                    "error": "Completed delivery status cannot be changed through record editing. Use the real delivery workflow."
                }), 409

            before = {key: row.get(key) for key in changes}

            result = orders.update_one(
                {"id": oid, "order_type": "PURCHASE"},
                {"$set": changes},
                session=mongo_session,
            )

            if result.matched_count != 1:
                raise RuntimeError("Purchase order changed; retry.")

            _mongo_log_admin(
                u,
                "EDIT_PURCHASE",
                f"orders#{oid}",
                json.dumps(
                    {"before": before, "after": changes},
                    ensure_ascii=False,
                    default=str
                )[:4000],
                session_db=mongo_session,
            )

        return jsonify({
            "ok": True,
            "warning": "Order record only. Wallet, stock, supplier transactions and delivered keys are unchanged. Order ID and Customer ID are immutable."
        })

    except Exception:
        app.logger.exception("MongoDB purchase order edit failed")
        return jsonify({"ok": False, "error": "Purchase order could not be updated."}), 500


@app.route("/api/admin/settle-order", methods=["POST"])
def api_admin_settle_order():
    u = current_user()
    if not _is_admin(u):
        return jsonify({"ok": False, "error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}
    try:
        oid = int(data.get("id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid order ID"}), 400

    tname = data.get("table") if data.get("table") in ("orders", "deposits") else "orders"

    try:
        with transaction() as mongo_session:
            row = orders.find_one(
                {"id": oid}, session=mongo_session
            )

            if not row:
                return jsonify({"ok": False, "error": "Order not found"}), 404

            if str(row.get("order_type") or "").upper() == "PURCHASE":
                return jsonify({
                    "ok": False,
                    "error": "Purchase orders cannot be settled as wallet credits."
                }), 400

            status_val = str(row.get("status") or "").lower()
            amount = float(row.get("amount") or row.get("price") or 0)
            uid = row.get("user_id")

            if status_val not in ("paid", "completed", "settled", "done"):
                result = orders.update_one(
                    {
                        "id": oid,
                        "status": row.get("status"),
                    },
                    {"$set": {"status": "paid"}},
                    session=mongo_session,
                )
                if result.modified_count != 1:
                    raise RuntimeError("Order status changed; please retry.")

                if uid and amount > 0:
                    user_result = users.update_one(
                        {"id": int(uid)},
                        {"$inc": {"balance": amount}},
                        session=mongo_session,
                    )
                    if user_result.modified_count != 1:
                        raise RuntimeError("Order user not found; settlement cancelled.")

                    if str(row.get("order_type") or "").upper() == "RESELLER_UPGRADE":
                        users.update_one(
                            {"id": int(uid)},
                            {"$set": {"role": "reseller"}},
                            session=mongo_session,
                        )

            _mongo_log_admin(
                u,
                "SETTLE_ORDER",
                f"{tname}#{oid}",
                f"amount={amount}",
                session_db=mongo_session,
            )

        return jsonify({"ok": True})

    except Exception as e:
        app.logger.exception("MongoDB order settlement failed")
        return jsonify({"ok": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
