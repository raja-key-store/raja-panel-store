import re

# 1. app.py থেকে পুরোনো কনফ্লিক্টিং ব্লক পরিষ্কার করে পরিচ্ছন্ন রাউট বসানো
with open("app.py", "r", encoding="utf-8") as f:
    app_code = f.read()

header_imports = "import os, re, time, sqlite3, datetime\n"
if not app_code.startswith(header_imports):
    app_code = header_imports + app_code

# পুরোনো product_videos / product-video / _ensure_video_cols ব্লকগুলো সরানো
app_code = re.sub(
    r'(@app\.route\([^\n]*\)\s*\n)+def _ensure_video_cols',
    'def _ensure_video_cols',
    app_code
)
app_code = re.sub(
    r'def _ensure_video_cols\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)',
    '',
    app_code,
    flags=re.DOTALL
)
for route_pat in [
    r'@app\.route\(["\']/api/product_videos["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)',
    r'@app\.route\(["\']/api/admin/product-video["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)',
    r'@app\.route\(["\']/api/admin/product-video/delete["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)',
    r'@app\.route\(["\']/static/uploads/videos/<path:filename>["\'][^\n]*\)\s*\ndef\s+[a-zA-Z0-9_]+\([^\)]*\):.*?(?=\n@app\.route|\ndef |\nif __name__|$)',
]:
    app_code = re.sub(route_pat, '', app_code, flags=re.DOTALL)

clean_backend_block = """
def _raja_ensure_video_table(conn=None):
    own = False
    if conn is None:
        conn = get_db()
        own = True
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
    if own:
        conn.close()

@app.route("/api/product_videos", methods=["GET"])
def raja_get_product_videos_clean():
    try:
        conn = get_db()
        _raja_ensure_video_table(conn)
        rows = conn.execute("SELECT product_name, video_url FROM product_videos").fetchall()
        conn.close()
        videos = {}
        for r in rows:
            pname = r["product_name"] if hasattr(r, "keys") else r[0]
            vurl = r["video_url"] if hasattr(r, "keys") else r[1]
            if pname and vurl:
                videos[pname] = vurl
        return jsonify({"ok": True, "videos": videos})
    except Exception as e:
        return jsonify({"ok": False, "videos": {}, "error": str(e)}), 500

@app.route("/api/admin/product-video", methods=["POST"])
def raja_upload_product_video_clean():
    try:
        product_name = (request.form.get("product_name") or request.form.get("name") or "").strip()
        if not product_name and request.is_json:
            j = request.get_json(silent=True) or {}
            product_name = (j.get("product_name") or j.get("name") or "").strip()
        if not product_name:
            return jsonify({"ok": False, "error": "Product name missing"}), 400

        up_file = None
        if request.files:
            up_file = request.files.get("video_file") or request.files.get("file") or request.files.get("video")
            if not up_file and len(request.files) > 0:
                up_file = next(iter(request.files.values()))

        if not up_file or not getattr(up_file, "filename", ""):
            return jsonify({"ok": False, "error": "No video file selected"}), 400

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
        now_iso = datetime.datetime.now(datetime.UTC).isoformat()

        conn = get_db()
        _raja_ensure_video_table(conn)
        conn.execute(\"\"\"
            INSERT INTO product_videos (product_name, video_url, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(product_name) DO UPDATE SET
                video_url = excluded.video_url,
                updated_at = excluded.updated_at
        \"\"\", (product_name, video_url, now_iso))
        conn.commit()
        conn.close()

        return jsonify({"ok": True, "product_name": product_name, "video_url": video_url})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/admin/product-video/delete", methods=["POST"])
def raja_delete_product_video_clean():
    try:
        data = request.get_json(silent=True) or {}
        product_name = (
            data.get("product_name")
            or data.get("name")
            or request.form.get("product_name")
            or request.form.get("name")
            or ""
        ).strip()
        if not product_name:
            return jsonify({"ok": False, "error": "Product name missing"}), 400

        conn = get_db()
        _raja_ensure_video_table(conn)
        row = conn.execute("SELECT video_url FROM product_videos WHERE product_name = ?", (product_name,)).fetchone()
        video_url = ""
        if row:
            video_url = (row["video_url"] if hasattr(row, "keys") else row[0]) or ""

        conn.execute("DELETE FROM product_videos WHERE product_name = ?", (product_name,))
        conn.commit()
        conn.close()

        if video_url.startswith("/static/uploads/videos/"):
            rel_name = os.path.basename(video_url)
            vid_dir = os.path.realpath(os.path.join(app.root_path, "static", "uploads", "videos"))
            target = os.path.realpath(os.path.join(vid_dir, rel_name))
            if target.startswith(vid_dir + os.sep) and os.path.isfile(target):
                try:
                    os.remove(target)
                except Exception:
                    pass

        return jsonify({"ok": True, "product_name": product_name, "deleted": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/static/uploads/videos/<path:filename>")
def raja_serve_video_clean(filename):
    from flask import send_from_directory, abort
    vid_dir = os.path.realpath(os.path.join(app.root_path, "static", "uploads", "videos"))
    safe_name = os.path.basename(filename)
    full_path = os.path.realpath(os.path.join(vid_dir, safe_name))
    if not full_path.startswith(vid_dir + os.sep) or not os.path.isfile(full_path):
        abort(404)
    ext = os.path.splitext(safe_name)[1].lower()
    mime = {".mp4": "video/mp4", ".webm": "video/webm", ".ogg": "video/ogg", ".mov": "video/quicktime", ".m4v": "video/mp4"}.get(ext, "video/mp4")
    return send_from_directory(vid_dir, safe_name, mimetype=mime, conditional=True)
"""

if 'if __name__ == "__main__":' in app_code:
    app_code = app_code.replace('if __name__ == "__main__":', clean_backend_block + '\n\nif __name__ == "__main__":', 1)
elif "if __name__" in app_code:
    app_code = app_code.replace("if __name__", clean_backend_block + "\n" + "if __name__", 1)
else:
    app_code += "\n" + clean_backend_block

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

# 2. templates/index.html থেকে আগের সব ভারী প্যাচ সরিয়ে একদম পরিষ্কার প্লেয়ার + আপলোড + রিমুভ সিস্টেম বসানো
with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

for s_tag, e_tag in [
    ("<!-- START_RAJA_PLAYER_FIX -->", "<!-- END_RAJA_PLAYER_FIX -->"),
    ("<!-- START_RAJA_CLEAN_VIDEO_UI -->", "<!-- END_RAJA_CLEAN_VIDEO_UI -->"),
]:
    while s_tag in html and e_tag in html:
        a = html.find(s_tag)
        b = html.find(e_tag) + len(e_tag)
        html = html[:a] + html[b:]

clean_ui_block = """<!-- START_RAJA_CLEAN_VIDEO_UI -->
<style id="raja-clean-video-style">
  .raja-clean-vid-box {
    width: 100%;
    margin-bottom: 10px;
    padding: 8px;
    border-radius: 12px;
    background: rgba(12, 16, 30, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.25);
  }
  .raja-clean-vid-box video {
    width: 100%;
    max-height: 210px;
    border-radius: 9px;
    background: #05070e;
    display: block;
  }
  .raja-clean-vid-actions {
    display: flex;
    gap: 8px;
    margin-top: 8px;
    flex-wrap: wrap;
  }
  .raja-clean-vid-btn {
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    border: 1px solid rgba(94, 234, 212, 0.45);
    background: rgba(15, 35, 48, 0.95);
    color: #5eead4;
  }
  .raja-clean-vid-btn.remove {
    border-color: rgba(251, 113, 133, 0.5);
    background: rgba(45, 14, 24, 0.95);
    color: #fda4af;
  }
</style>
<input type="file" id="rajaCleanVideoInput" accept="video/*" style="display:none" />
<script>
(function() {
  let rajaVideoMap = {};
  let rajaPendingProduct = "";
  let rajaRenderScheduled = false;

  const fileInput = document.getElementById("rajaCleanVideoInput");
  if (fileInput) {
    fileInput.addEventListener("change", async function() {
      const f = fileInput.files && fileInput.files[0];
      const pname = rajaPendingProduct;
      fileInput.value = "";
      if (!f || !pname) return;

      const fd = new FormData();
      fd.append("product_name", pname);
      fd.append("video_file", f);

      try {
        const res = await fetch("/api/admin/product-video", { method: "POST", body: fd });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data.ok) {
          rajaVideoMap[pname] = data.video_url;
          rajaScheduleRender();
        } else {
          alert(data.error || "Upload failed");
        }
      } catch (e) {
        alert("Upload error: " + (e && e.message ? e.message : e));
      }
    });
  }

  window.rajaOpenVideoPicker = function(productName) {
    rajaPendingProduct = productName;
    if (fileInput) fileInput.click();
  };

  window.rajaRemoveProductVideo = async function(productName) {
    if (!confirm("এই ভিডিওটি রিমুভ করতে চান?")) return;
    try {
      const res = await fetch("/api/admin/product-video/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_name: productName })
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data.ok) {
        delete rajaVideoMap[productName];
        rajaScheduleRender();
      } else {
        alert(data.error || "Remove failed");
      }
    } catch (e) {
      alert("Remove error: " + (e && e.message ? e.message : e));
    }
  };

  async function rajaFetchVideosOnce() {
    try {
      const res = await fetch("/api/product_videos", { cache: "no-store" });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data && data.videos) {
        rajaVideoMap = data.videos;
        rajaScheduleRender();
      }
    } catch (_) {}
  }

  function rajaFindCards() {
    if (typeof rajaGetMainProductCards === "function") {
      const c = rajaGetMainProductCards();
      if (Array.isArray(c) && c.length) return c;
    }
    const btns = Array.from(document.querySelectorAll("button"));
    const cards = [];
    for (const b of btns) {
      if ((b.innerText || "").toUpperCase().includes("PURCHASE KEY")) {
        let el = b.parentElement;
        for (let i = 0; i < 6 && el; i++) {
          if (el.offsetHeight > 180 && el.offsetWidth > 200) {
            if (!cards.includes(el)) cards.push(el);
            break;
          }
          el = el.parentElement;
        }
      }
    }
    return cards;
  }

  function rajaCardTitle(card) {
    if (typeof rajaGetProductNameFromCard === "function") {
      const n = rajaGetProductNameFromCard(card);
      if (n) return n.trim();
    }
    const h = card.querySelector("h1, h2, h3, h4, .font-bold, .font-extrabold");
    return h ? (h.innerText || "").trim() : "Product";
  }

  function rajaRenderCards() {
    rajaRenderScheduled = false;
    const cards = rajaFindCards();
    cards.forEach(card => {
      const pname = rajaCardTitle(card);
      const vurl = rajaVideoMap[pname] || "";
      let box = card.querySelector(".raja-clean-vid-box");
      if (!box) {
        box = document.createElement("div");
        box.className = "raja-clean-vid-box";
        card.insertBefore(box, card.firstChild);
      }

      const prevUrl = box.dataset.currentUrl || "";
      if (prevUrl === vurl && box.dataset.rendered === "1") return;
      box.dataset.currentUrl = vurl;
      box.dataset.rendered = "1";

      const safeArg = pname.replace(/'/g, "\\'");
      if (vurl) {
        box.innerHTML = `
          <video controls playsinline webkit-playsinline preload="metadata" src="${vurl}"></video>
          <div class="raja-clean-vid-actions">
            <button type="button" class="raja-clean-vid-btn" onclick="rajaOpenVideoPicker('${safeArg}')">Change Video</button>
            <button type="button" class="raja-clean-vid-btn remove" onclick="rajaRemoveProductVideo('${safeArg}')">Remove</button>
          </div>
        `;
      } else {
        box.innerHTML = `
          <div style="font-size:12px;color:#94a3b8;">No video set yet for <strong>${pname}</strong></div>
          <div class="raja-clean-vid-actions">
            <button type="button" class="raja-clean-vid-btn" onclick="rajaOpenVideoPicker('${safeArg}')">Upload Video</button>
          </div>
        `;
      }
    });
  }

  function rajaScheduleRender() {
    if (rajaRenderScheduled) return;
    rajaRenderScheduled = true;
    requestAnimationFrame(rajaRenderCards);
  }

  window.addEventListener("DOMContentLoaded", () => {
    rajaFetchVideosOnce();
    setTimeout(rajaRenderCards, 300);
  });
})();
</script>
<!-- END_RAJA_CLEAN_VIDEO_UI -->"""

if "</body>" in html:
    html = html.replace("</body>", clean_ui_block + "\n</body>", 1)
else:
    html += "\n" + clean_ui_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Applied clean, non-looping video upload + persistence + remove system.")
