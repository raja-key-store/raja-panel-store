import re

with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# শুরুতে পরিষ্কার ইমপোর্ট নিশ্চিত করা
clean_header = "import os, re, time, datetime\n"
if not code.startswith(clean_header):
    code = clean_header + code

# _ensure_video_cols ফাংশনকে নিরাপদ করা
ensure_fn = """def _ensure_video_cols(conn=None):
    own_conn = False
    if conn is None:
        conn = get_db()
        own_conn = True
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
    if own_conn:
        conn.close()
"""

if "def _ensure_video_cols(" in code:
    code = re.sub(
        r"def _ensure_video_cols\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)",
        ensure_fn.strip(),
        code,
        count=1,
        flags=re.DOTALL,
    )
else:
    code = ensure_fn + "\n" + code

# আপলোড রাউট পরিষ্কারভাবে সেট করা
upload_route = """@app.route("/api/admin/product-video", methods=["POST"])
def api_admin_product_video_save():
    import os, re, time, datetime
    try:
        u = current_user() if "current_user" in globals() else None
        if u and str(u.get("role", "")).lower() not in ("admin", "reseller", "user"):
            return jsonify({"ok": False, "error": "Unauthorized role"}), 403

        product_name = (request.form.get("product_name") or request.form.get("name") or "").strip()
        video_url = (request.form.get("video_url") or "").strip()
        if not product_name and request.is_json:
            j = request.get_json(silent=True) or {}
            product_name = (j.get("product_name") or j.get("name") or "").strip()
            video_url = (j.get("video_url") or "").strip()

        if not product_name:
            return jsonify({"ok": False, "error": "Product name is required"}), 400

        up_file = None
        if request.files:
            up_file = request.files.get("video_file") or request.files.get("file") or request.files.get("video")
            if not up_file and len(request.files) > 0:
                up_file = next(iter(request.files.values()))

        if up_file and getattr(up_file, "filename", ""):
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

        if not video_url:
            return jsonify({"ok": False, "error": "No video file selected"}), 400

        conn = get_db()
        _ensure_video_cols(conn)
        cur = conn.cursor()
        now_str = datetime.datetime.utcnow().isoformat()
        cur.execute(\"\"\"
            INSERT INTO product_videos (product_name, video_url, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(product_name) DO UPDATE SET video_url = excluded.video_url, updated_at = excluded.updated_at
        \"\"\", (product_name, video_url, now_str))
        conn.commit()
        conn.close()

        return jsonify({"ok": True, "product_name": product_name, "video_url": video_url})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
"""

# ডিলিট রাউট পরিষ্কারভাবে সেট করা
delete_route = """@app.route("/api/admin/product-video/delete", methods=["POST"])
def api_admin_product_video_remove():
    import os, datetime
    try:
        u = current_user() if "current_user" in globals() else None
        if u and str(u.get("role", "")).lower() not in ("admin", "reseller", "user"):
            return jsonify({"ok": False, "error": "Unauthorized role"}), 403

        data = request.get_json(silent=True) or {}
        product_name = (
            data.get("product_name")
            or data.get("name")
            or request.form.get("product_name")
            or request.form.get("name")
            or ""
        ).strip()

        if not product_name:
            return jsonify({"ok": False, "error": "Product name is required"}), 400

        conn = get_db()
        _ensure_video_cols(conn)
        cur = conn.cursor()
        row = cur.execute("SELECT video_url FROM product_videos WHERE product_name = ?", (product_name,)).fetchone()
        video_url = ""
        if row:
            video_url = (row["video_url"] if hasattr(row, "keys") else row[0]) or ""

        cur.execute("DELETE FROM product_videos WHERE product_name = ?", (product_name,))
        conn.commit()
        conn.close()

        if video_url.startswith("/static/uploads/videos/"):
            rel_name = os.path.basename(video_url)
            vid_dir = os.path.realpath(os.path.join(app.root_path, "static", "uploads", "videos"))
            target_file = os.path.realpath(os.path.join(vid_dir, rel_name))
            if target_file.startswith(vid_dir + os.sep) and os.path.isfile(target_file):
                try:
                    os.remove(target_file)
                except Exception:
                    pass

        return jsonify({"ok": True, "product_name": product_name, "deleted": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
"""

# পুরোনো /api/admin/product-video এবং /api/admin/product-video/delete রাউট থাকলে রিপ্লেস করা
up_pat = re.compile(
    r'@app\.route\(["\']/api/admin/product-video["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\nif __name__|$)',
    re.DOTALL,
)
del_pat = re.compile(
    r'@app\.route\(["\']/api/admin/product-video/delete["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\nif __name__|$)',
    re.DOTALL,
)

if up_pat.search(code):
    code = up_pat.sub(upload_route.strip(), code, count=1)
else:
    code = code.replace("if __name__", upload_route + "\n" + "if __name__", 1) if "if __name__" in code else code + "\n" + upload_route

if del_pat.search(code):
    code = del_pat.sub(delete_route.strip(), code, count=1)
else:
    code = code.replace("if __name__", delete_route + "\n" + "if __name__", 1) if "if __name__" in code else code + "\n" + delete_route

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Successfully configured persistent video upload & remove endpoints.")
