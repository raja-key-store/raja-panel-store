with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

helper_fn = """def _ensure_video_cols(conn):
    cur = conn.cursor()
    cur.execute(\"\"\"
        CREATE TABLE IF NOT EXISTS product_videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT UNIQUE NOT NULL,
            video_url TEXT NOT NULL,
            updated_at TEXT
        )
    \"\"\")
    cols = [r[1] for r in cur.execute("PRAGMA table_info(product_videos)").fetchall()]
    if "updated_at" not in cols:
        cur.execute("ALTER TABLE product_videos ADD COLUMN updated_at TEXT")
    conn.commit()
"""

if "def _ensure_video_cols(" not in code:
    target = "def api_get_product_videos_v2"
    if target in code:
        code = code.replace(target, helper_fn + "\n\n" + target, 1)
    elif "if __name__" in code:
        code = code.replace("if __name__", helper_fn + "\n\n" + "if __name__", 1)
    else:
        code = code + "\n\n" + helper_fn

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Added _ensure_video_cols(conn) to app.py.")
