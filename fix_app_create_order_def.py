with open("app.py", "r", encoding="utf-8") as f:
    src = f.read()

helper_block = '''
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
    req = _fg_req.Request(
        url,
        data=_fg_json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Android 14; Mobile)",
        },
        method="POST",
    )
    with _fg_req.urlopen(req, timeout=15) as resp:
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
'''

if "def create_famgateway_order(" not in src:
    target = "def raja_create_deposit():"
    if target in src:
        src = src.replace(target, helper_block + "\n\n" + target, 1)
    else:
        src = helper_block + "\n" + src

with open("app.py", "w", encoding="utf-8") as f:
    f.write(src)

print("Added create_famgateway_order & check_famgateway_order_status directly into app.py")
