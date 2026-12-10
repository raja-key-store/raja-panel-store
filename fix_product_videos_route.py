import re

with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# _ensure_video_cols এর ঠিক আগে কোনো @app.route থাকলে সেটি সরিয়ে দেওয়া
code = re.sub(
    r'(@app\.route\([^\n]*\)\s*\n)+def _ensure_video_cols',
    'def _ensure_video_cols',
    code
)

# /api/product_videos রাউট যেন সবসময় product_videos টেবিল থেকে {product_name: video_url} রিটার্ন করে
get_videos_route = """@app.route("/api/product_videos", methods=["GET"])
def api_get_product_videos_fixed():
    import sqlite3
    try:
        conn = get_db()
        _ensure_video_cols(conn)
        rows = conn.execute("SELECT product_name, video_url FROM product_videos").fetchall()
        conn.close()
        out = {}
        for r in rows:
            pname = r["product_name"] if hasattr(r, "keys") else r[0]
            vurl = r["video_url"] if hasattr(r, "keys") else r[1]
            if pname and vurl:
                out[pname] = vurl
        return jsonify({"ok": True, "videos": out, "data": out})
    except Exception as e:
        return jsonify({"ok": False, "videos": {}, "error": str(e)}), 500
"""

pat = re.compile(
    r'@app\.route\(["\']/api/product_videos["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)',
    re.DOTALL,
)
if pat.search(code):
    code = pat.sub(get_videos_route.strip(), code, count=1)
else:
    code = code.replace("if __name__", get_videos_route + "\n" + "if __name__", 1) if "if __name__" in code else code + "\n" + get_videos_route

# DeprecationWarning দূর করা
code = code.replace("datetime.datetime.utcnow()", "datetime.datetime.now(datetime.UTC)")

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Fixed /api/product_videos route mapping and removed utcnow warning.")
