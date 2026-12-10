import os
import sqlite3

db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")
conn = sqlite3.connect(db_path)
cols = [c[1] for c in conn.execute("PRAGMA table_info(products_catalog)").fetchall()]
if "reseller_price" not in cols:
    conn.execute("ALTER TABLE products_catalog ADD COLUMN reseller_price REAL DEFAULT NULL")
    conn.commit()
conn.close()

with open("app.py", "r", encoding="utf-8") as f:
    src = f.read()

start_tag = "# === ADMIN CUSTOM RESELLER PRICE BLOCK ==="
end_tag = "# === END ADMIN CUSTOM RESELLER PRICE BLOCK ==="
while start_tag in src and end_tag in src:
    s = src.find(start_tag)
    e = src.find(end_tag, s) + len(end_tag)
    src = src[:s] + src[e:]

custom_block = f"""{start_tag}
def _ensure_reseller_price_col(conn):
    cols = [c[1] for c in conn.execute("PRAGMA table_info(products_catalog)").fetchall()]
    if "reseller_price" not in cols:
        conn.execute("ALTER TABLE products_catalog ADD COLUMN reseller_price REAL DEFAULT NULL")
        conn.commit()

def resolve_price_for_user(conn, username: str, product: str, plan: str, fallback_price: float) -> tuple[float, str, float]:
    _ensure_reseller_price_col(conn)
    base_price = round(float(fallback_price or 0.0), 2)
    urow = conn.execute("SELECT role FROM users WHERE username = ?", (username,)).fetchone()
    role_val = str(urow["role"] if urow and urow["role"] else "User").strip()
    if role_val.lower() == "reseller":
        prow = conn.execute(
            "SELECT price, reseller_price FROM products_catalog WHERE product_name = ? AND plan = ? ORDER BY id DESC LIMIT 1",
            (product, plan)
        ).fetchone()
        if prow:
            cat_base = round(float(prow["price"] or base_price), 2)
            r_price = prow["reseller_price"]
            if r_price is not None and str(r_price).strip() != "":
                final_val = round(float(r_price), 2)
                return max(0.0, final_val), role_val, cat_base
        return base_price, role_val, base_price
    return base_price, role_val, base_price

@app.route("/api/admin/set_reseller_price", methods=["POST"])
def api_admin_set_reseller_price():
    user = get_current_user()
    if not user:
        return jsonify({{"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}}), 401
    if not is_admin_session(user):
        return jsonify({{"status": "error", "message": "Admin access required"}}), 403
    data = request.json or {{}}
    product_name = (data.get("product_name") or "").strip()
    plan = (data.get("plan") or "").strip()
    raw_rp = data.get("reseller_price")
    if not product_name or not plan:
        return jsonify({{"status": "error", "message": "Product and plan required"}}), 400
    try:
        rp_val = round(float(raw_rp), 2)
        if rp_val < 0:
            return jsonify({{"status": "error", "message": "Invalid reseller price"}}), 400
    except (TypeError, ValueError):
        return jsonify({{"status": "error", "message": "Enter valid reseller price"}}), 400

    conn = get_db()
    _ensure_reseller_price_col(conn)
    conn.execute(
        "UPDATE products_catalog SET reseller_price = ? WHERE product_name = ? AND plan = ?",
        (rp_val, product_name, plan)
    )
    conn.commit()
    conn.close()
    return jsonify({{"status": "success", "message": f"Reseller price for {{product_name}} ({{plan}}) set to ₹{{rp_val:g}}"}})
{end_tag}
"""

if 'if __name__ == "__main__":' in src:
    src = src.replace('if __name__ == "__main__":', custom_block + '\n\nif __name__ == "__main__":', 1)
else:
    src = src + "\n" + custom_block

# deliver_key_to_user এর ভেতরে অ্যাডমিন-সেট করা reseller_price প্রয়োগ করা
old_header = "def deliver_key_to_user(conn, username: str, product: str, plan: str, price: float, now_iso: str) -> str:"
if old_header in src and "resolve_price_for_user(" not in src:
    src = src.replace(
        old_header,
        old_header + """
    final_price, buyer_role, reg_price = resolve_price_for_user(conn, username, product, plan, price)
    price = final_price
""",
        1,
    )

old_tx = 'f"Product: {product} • Plan: {plan} • Role: {buyer_role}" + (f" ({disc_pct:g}% Reseller Off)" if disc_pct > 0 else "") + f" | Key: {assigned_key}"'
new_tx = 'f"Product: {product} • Plan: {plan} • Role: {buyer_role}" + (f" (Reseller ₹{price:g} / Reg ₹{reg_price:g})" if buyer_role.lower() == "reseller" and price != reg_price else "") + f" | Key: {assigned_key}"'
if old_tx in src:
    src = src.replace(old_tx, new_tx, 1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(src)

print("Admin-controlled reseller pricing enabled successfully.")
