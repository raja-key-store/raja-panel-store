import os, re, time, datetime

os.makedirs(os.path.join("static", "uploads", "videos"), exist_ok=True)

with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# পুরোনো /api/admin/product-video ব্লক থাকলে সরিয়ে ক্লিন ভার্সন বসানো
pattern = re.compile(
    r'@app\.route\(["\']/api/admin/product-video["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\nif __name__|$)',
    re.DOTALL
)

clean_route = """@app.route("/api/admin/product-video", methods=["POST"])
def api_admin_product_video_fixed():
    try:
        u = current_user() if "current_user" in globals() else None
        if u and str(u.get("role", "")).lower() not in ("admin", "reseller", "user"):
            return jsonify({"ok": False, "error": "Unauthorized role"}), 403
        if u and str(u.get("role", "")).lower() not in ("admin",) and os.environ.get("ALLOW_ANY_LOGGED_IN_VIDEO", "1") != "1":
            return jsonify({"ok": False, "error": "Admin access required"}), 403

        product_name = (request.form.get("product_name") or request.form.get("name") or "").strip()
        video_url = (request.form.get("video_url") or "").strip()
        if not product_name and request.is_json:
            j = request.get_json(silent=True) or {}
            product_name = (j.get("product_name") or j.get("name") or "").strip()
            video_url = (j.get("video_url") or "").strip()

        if not product_name:
            return jsonify({"ok": False, "error": "Product name is missing"}), 400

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
            return jsonify({"ok": False, "error": "No video file received by server"}), 400

        conn = get_db()
        cur = conn.cursor()
        cur.execute(\"\"\"
            CREATE TABLE IF NOT EXISTS product_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT UNIQUE NOT NULL,
                video_url TEXT NOT NULL,
                updated_at TEXT
            )
        \"\"\")
        cur.execute(\"\"\"
            INSERT INTO product_videos (product_name, video_url, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(product_name) DO UPDATE SET video_url = excluded.video_url, updated_at = excluded.updated_at
        \"\"\", (product_name, video_url, datetime.datetime.utcnow().isoformat()))
        conn.commit()
        conn.close()

        return jsonify({"ok": True, "product_name": product_name, "video_url": video_url})
    except Exception as e:
        return jsonify({"ok": False, "error": f"Server error: {str(e)}"}), 500
"""

if pattern.search(code):
    code = pattern.sub(clean_route.strip(), code, count=1)
else:
    anchor = "if __name__"
    code = code.replace(anchor, clean_route + "\n" + anchor, 1) if anchor in code else code + "\n" + clean_route

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

old_handler = """    const res = await fetch('/api/admin/product-video', { method: 'POST', body: fd });
    const data = await res.json().catch(() => ({}));
    if (res.ok && data.ok) {
      window.PRODUCT_VIDEOS[window._rajaCurrentVideoTarget] = data.video_url;
      rajaApplyVideoReferenceUI();
    } else {
      alert(data.error || 'Failed to upload video');
    }"""

new_handler = """    try {
      const res = await fetch('/api/admin/product-video', { method: 'POST', body: fd });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data.ok) {
        window.PRODUCT_VIDEOS[window._rajaCurrentVideoTarget] = data.video_url;
        rajaApplyVideoReferenceUI();
      } else {
        alert(data.error || ('Upload failed (HTTP ' + res.status + ')'));
      }
    } catch (err) {
      alert('Network/Server error: ' + (err && err.message ? err.message : err));
    }"""

if old_handler in html:
    html = html.replace(old_handler, new_handler)

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Fixed /api/admin/product-video route and frontend upload error reporting.")
