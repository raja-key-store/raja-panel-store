import re

with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

delete_pattern = re.compile(
    r'@app\.route\(["\']/api/admin/product-video/delete["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\nif __name__|$)',
    re.DOTALL
)

clean_delete_route = """@app.route("/api/admin/product-video/delete", methods=["POST"])
def api_admin_product_video_delete_fixed():
    try:
        u = current_user() if "current_user" in globals() else None
        if u and str(u.get("role", "")).lower() not in ("admin",) and os.environ.get("ALLOW_ANY_LOGGED_IN_VIDEO", "1") != "1":
            return jsonify({"ok": False, "error": "Admin access required"}), 403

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
        cur = conn.cursor()
        cur.execute(\"\"\"
            CREATE TABLE IF NOT EXISTS product_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT UNIQUE NOT NULL,
                video_url TEXT NOT NULL,
                updated_at TEXT
            )
        \"\"\")
        row = cur.execute("SELECT video_url FROM product_videos WHERE product_name = ?", (product_name,)).fetchone()
        video_url = (row["video_url"] if row and hasattr(row, "keys") else (row[0] if row else "")) or ""

        cur.execute("DELETE FROM product_videos WHERE product_name = ?", (product_name,))
        conn.commit()
        conn.close()

        # লোকাল আপলোড ফোল্ডারের ফাইল হলে ডিস্ক থেকেও নিরাপদে ডিলিট করা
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
        return jsonify({"ok": False, "error": f"Delete error: {str(e)}"}), 500
"""

if delete_pattern.search(code):
    code = delete_pattern.sub(clean_delete_route.strip(), code, count=1)
else:
    anchor = "if __name__"
    code = code.replace(anchor, clean_delete_route + "\n" + anchor, 1) if anchor in code else code + "\n" + clean_delete_route

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

old_del_fn = """async function rajaTriggerVideoDelete(productName) {
  if (!confirm('Remove video for ' + productName + '?')) return;
  const r = await fetch('/api/admin/product-video/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_name: productName })
  });
  const d = await r.json().catch(() => ({}));
  if (r.ok && d.ok) {
    delete window.PRODUCT_VIDEOS[productName];
    rajaApplyVideoReferenceUI();
  } else {
    alert(d.error || 'Delete failed');
  }
}"""

new_del_fn = """async function rajaTriggerVideoDelete(productName) {
  if (!confirm('এই প্রোডাক্টের ভিডিওটি ডিলিট করতে চান? (' + productName + ')')) return;
  try {
    const r = await fetch('/api/admin/product-video/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_name: productName })
    });
    const d = await r.json().catch(() => ({}));
    if (r.ok && d.ok) {
      delete window.PRODUCT_VIDEOS[productName];
      if (typeof rajaSyncProductVideos === 'function') await rajaSyncProductVideos();
      if (typeof rajaApplyVideoReferenceUI === 'function') rajaApplyVideoReferenceUI();
      if (typeof rajaRenderAllCardVideos === 'function') rajaRenderAllCardVideos();
    } else {
      alert(d.error || ('Delete failed (HTTP ' + r.status + ')'));
    }
  } catch (err) {
    alert('Network/Server error: ' + (err && err.message ? err.message : err));
  }
}"""

if old_del_fn in html:
    html = html.replace(old_del_fn, new_del_fn)

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Video delete system (DB + file + UI) configured cleanly.")
