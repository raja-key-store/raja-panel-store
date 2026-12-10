with open("app.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

# যে লাইনগুলোতে অপ্রত্যাশিত বাড়তি ইন্ডেন্ট আছে তা ক্লিন করা
cleaned = []
for i, line in enumerate(lines):
    # লাইন 100-120 এর ভেতরে যদি '        try:' বা '            cols =' এর মতো 8/12 স্পেস থাকে যেখানে 4 স্পেস হওয়ার কথা
    if 95 <= i <= 125 and line.startswith("        ") and not line.startswith("            "):
        # আগের লাইনটি যদি def init_db বা ফাংশন হেডার হয় তবে 4 স্পেস ইন্ডেন্ট দিন
        if cleaned and cleaned[-1].lstrip().startswith("def "):
            cleaned.append("    " + line.lstrip())
            continue
    cleaned.append(line)

code = "".join(cleaned)

# যদি এখনও IndentationError থাকে তবে migration_snippet কে নিরাপদ 4-স্পেস ব্লকে প্রতিস্থাপন করুন
bad_block = """        try:
            cols = [r[1] for r in cur.execute("PRAGMA table_info(products_catalog)").fetchall()]
            if "reseller_price" not in cols:
                cur.execute("ALTER TABLE products_catalog ADD COLUMN reseller_price REAL")
                conn.commit()
        except Exception:
            pass"""

good_block = """    try:
        cols = [r[1] for r in cur.execute("PRAGMA table_info(products_catalog)").fetchall()]
        if "reseller_price" not in cols:
            cur.execute("ALTER TABLE products_catalog ADD COLUMN reseller_price REAL")
            conn.commit()
    except Exception:
        pass"""

if bad_block in code:
    code = code.replace(bad_block, good_block)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Fixed indentation in app.py")
