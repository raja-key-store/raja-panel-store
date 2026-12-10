with open("app.py", "r", encoding="utf-8") as f:
    src = f.read()

helper_fn = """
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

def compute_effective_price(conn, username: str, base_price: float) -> tuple[float, str, float]:
    base_val = round(float(base_price or 0.0), 2)
    row = conn.execute("SELECT role FROM users WHERE username = ?", (username,)).fetchone()
    role_val = str(row["role"] if row and row["role"] else "User").strip()
    if role_val.lower() == "reseller":
        pct = get_reseller_discount_percent()
        final_val = round(base_val * (1.0 - pct / 100.0), 2)
        return final_val, role_val, pct
    return base_val, role_val, 0.0
"""

target_fn_header = "def deliver_key_to_user(conn, username: str, product: str, plan: str, price: float, now_iso: str) -> str:"
if target_fn_header in src and "def compute_effective_price(" not in src:
    replacement_block = helper_fn + "\n" + target_fn_header + """
    final_price, buyer_role, disc_pct = compute_effective_price(conn, username, price)
    price = final_price
"""
    src = src.replace(target_fn_header, replacement_block, 1)

old_tx_details = 'f"Product: {product} • Plan: {plan} | Key: {assigned_key}"'
new_tx_details = 'f"Product: {product} • Plan: {plan} • Role: {buyer_role}" + (f" ({disc_pct:g}% Reseller Off)" if disc_pct > 0 else "") + f" | Key: {assigned_key}"'
if old_tx_details in src:
    src = src.replace(old_tx_details, new_tx_details, 1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(src)

print("Reseller discount & User full-price logic applied to deliver_key_to_user.")
