with open("fam_and_key_engine.py", "r", encoding="utf-8") as f:
    src = f.read()

# status চেক করার সময় famgateway-এর "captured" স্ট্যাটাসকেও paid হিসেবে ধরা
old_check = 'is_paid = bool(info.get("is_paid")) or status_val in ('
new_check = 'is_paid = bool(info.get("is_paid")) or status_val in ("captured",'

if old_check in src and new_check not in src:
    src = src.replace(old_check, new_check, 1)

with open("fam_and_key_engine.py", "w", encoding="utf-8") as f:
    f.write(src)

print("Updated fam_and_key_engine.py for FamGateway captured/expired statuses.")
