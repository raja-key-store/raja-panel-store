import os, re

# 1. Backend (app.py): প্রোডাক্ট ভিডিও সংরক্ষণ ও আপলোড/রিমুভ এন্ডপয়েন্ট যুক্ত করা
with open("app.py", "r", encoding="utf-8") as f:
    app_code = f.read()

if "product_videos" not in app_code:
    video_table_snippet = """
    try:
        cur.execute(\"\"\"
            CREATE TABLE IF NOT EXISTS product_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT UNIQUE NOT NULL,
                video_url TEXT NOT NULL,
                updated_at TEXT
            )
        \"\"\")
        conn.commit()
    except Exception:
        pass
"""
    if "def init_db(" in app_code:
        app_code = re.sub(
            r'(def init_db\([^\)]*\):.*?)(\n\n|\ndef )',
            lambda m: m.group(1) + video_table_snippet + m.group(2),
            app_code,
            count=1,
            flags=re.DOTALL
        )

video_routes_code = """
UPLOAD_VIDEO_DIR = os.path.join("static", "uploads", "videos")
os.makedirs(UPLOAD_VIDEO_DIR, exist_ok=True)

@app.route("/api/product-videos", methods=["GET"])
def api_get_product_videos():
    try:
        conn = get_db()
        rows = conn.execute("SELECT product_name, video_url, updated_at FROM product_videos").fetchall()
        conn.close()
        videos = {r["product_name"]: r["video_url"] for r in rows}
        return jsonify({"ok": True, "videos": videos})
    except Exception as e:
        return jsonify({"ok": False, "videos": {}, "error": str(e)})

@app.route("/api/admin/product-video", methods=["POST"])
def api_save_product_video():
    u = current_user()
    if not u or str(u.get("role", "")).lower() != "admin":
        return jsonify({"ok": False, "error": "Admin access required"}), 403
    product_name = (request.form.get("product_name") or "").strip()
    video_url = (request.form.get("video_url") or "").strip()
    if not product_name and request.is_json:
        data = request.get_json(silent=True) or {}
        product_name = (data.get("product_name") or "").strip()
        video_url = (data.get("video_url") or "").strip()
    if not product_name:
        return jsonify({"ok": False, "error": "Product name required"}), 400

    file = request.files.get("video_file") if request.files else None
    if file and file.filename:
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file.filename)
        fname = f"vid_{int(os.times()[4]*1000) if hasattr(os, 'times') else 1}_{safe_name}"
        import time
        fname = f"vid_{int(time.time())}_{safe_name}"
        save_path = os.path.join(UPLOAD_VIDEO_DIR, fname)
        file.save(save_path)
        video_url = f"/static/uploads/videos/{fname}"

    if not video_url:
        return jsonify({"ok": False, "error": "Video file or URL required"}), 400

    import datetime
    now_str = datetime.datetime.utcnow().isoformat()
    conn = get_db()
    conn.execute(\"\"\"
        INSERT INTO product_videos (product_name, video_url, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(product_name) DO UPDATE SET video_url=excluded.video_url, updated_at=excluded.updated_at
    \"\"\", (product_name, video_url, now_str))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "product_name": product_name, "video_url": video_url})

@app.route("/api/admin/product-video/delete", methods=["POST"])
def api_delete_product_video():
    u = current_user()
    if not u or str(u.get("role", "")).lower() != "admin":
        return jsonify({"ok": False, "error": "Admin access required"}), 403
    data = request.get_json(silent=True) or {}
    product_name = (data.get("product_name") or request.form.get("product_name") or "").strip()
    if not product_name:
        return jsonify({"ok": False, "error": "Product name required"}), 400
    conn = get_db()
    conn.execute("DELETE FROM product_videos WHERE product_name = ?", (product_name,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "product_name": product_name})
"""

if "/api/product-videos" not in app_code:
    anchor = "if __name__"
    if anchor in app_code:
        app_code = app_code.replace(anchor, video_routes_code + "\n" + anchor, 1)
    else:
        app_code += "\n" + video_routes_code

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

# 2. Frontend (templates/index.html): কার্ডের ওপরে ভিডিও প্লেয়ার, বড় ফন্ট ও ডট ডট (...) ছাড়া ক্লিন রেন্ডারিং
with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

video_ui_script = """
<input type="file" id="hiddenProductVideoInput" accept="video/mp4,video/webm,video/ogg,video/*" class="hidden" />
<script>
window.PRODUCT_VIDEOS = window.PRODUCT_VIDEOS || {};
window._pendingVideoProduct = null;

async function fetchProductVideosMap() {
  try {
    const res = await fetch('/api/product-videos');
    const data = await res.json().catch(() => ({}));
    if (data && data.videos) {
      window.PRODUCT_VIDEOS = data.videos;
    }
  } catch (e) {}
}

function isAdminUser() {
  try {
    const u = window.CURRENT_USER || window.currentUser || {};
    return String(u.role || '').toLowerCase() === 'admin';
  } catch (e) {
    return false;
  }
}

function triggerProductVideoUpload(prodName) {
  window._pendingVideoProduct = prodName;
  const inp = document.getElementById('hiddenProductVideoInput');
  if (!inp) return;
  inp.value = '';
  inp.onchange = async () => {
    const file = inp.files && inp.files[0];
    if (!file || !window._pendingVideoProduct) return;
    const fd = new FormData();
    fd.append('product_name', window._pendingVideoProduct);
    fd.append('video_file', file);
    const res = await fetch('/api/admin/product-video', { method: 'POST', body: fd });
    const data = await res.json().catch(() => ({}));
    if (res.ok && data.ok) {
      window.PRODUCT_VIDEOS[window._pendingVideoProduct] = data.video_url;
      alert('Video uploaded!');
      injectProductVideosIntoCards();
    } else {
      alert(data.error || 'Video upload failed');
    }
  };
  inp.click();
}

async function removeProductVideo(prodName) {
  if (!confirm('Remove video for ' + prodName + '?')) return;
  const res = await fetch('/api/admin/product-video/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_name: prodName })
  });
  const data = await res.json().catch(() => ({}));
  if (res.ok && data.ok) {
    delete window.PRODUCT_VIDEOS[prodName];
    injectProductVideosIntoCards();
  } else {
    alert(data.error || 'Failed to remove video');
  }
}

function buildCardVideoBlock(prodName) {
  const safeAttr = encodeURIComponent(prodName);
  const vidUrl = window.PRODUCT_VIDEOS[prodName] || '';
  const admin = isAdminUser();

  let htmlBlock = '<div class="raja-top-video-box mb-3 rounded-xl overflow-hidden bg-[#080d1a] border border-cyan-500/25 max-w-full">';
  if (vidUrl) {
    htmlBlock += `
      <video src="${vidUrl}" controls playsinline preload="metadata" class="w-full max-h-56 object-cover bg-black block"></video>
      <div class="px-3 py-2 flex items-center justify-between gap-2 bg-[#0b1326] border-t border-white/10 flex-wrap">
        <span class="text-xs font-bold text-emerald-300 leading-snug"><i class="fa-solid fa-circle-play mr-1"></i>${prodName}</span>
        ${admin ? `
          <div class="flex items-center gap-2 shrink-0">
            <button type="button" onclick="triggerProductVideoUpload(decodeURIComponent('${safeAttr}'))"
              class="px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-300 text-xs font-bold">Change Video</button>
            <button type="button" onclick="removeProductVideo(decodeURIComponent('${safeAttr}'))"
              class="px-2.5 py-1 rounded-lg bg-rose-500/15 border border-rose-400/40 text-rose-300 text-xs font-bold">Remove</button>
          </div>
        ` : ''}
      </div>
    `;
  } else if (admin) {
    htmlBlock += `
      <div class="px-3 py-2.5 flex items-center justify-between gap-2 bg-[#0b1326] flex-wrap">
        <span class="text-xs text-gray-200 font-medium leading-snug"><i class="fa-solid fa-video mr-1.5 text-cyan-400"></i>No video set yet for ${prodName}</span>
        <button type="button" onclick="triggerProductVideoUpload(decodeURIComponent('${safeAttr}'))"
          class="px-3 py-1.5 rounded-lg bg-cyan-500/20 border border-cyan-400/50 text-cyan-300 text-xs font-extrabold shrink-0">Upload Video</button>
      </div>
    `;
  } else {
    return '';
  }
  htmlBlock += '</div>';
  return htmlBlock;
}

function injectProductVideosIntoCards() {
  document.querySelectorAll('.raja-top-video-box').forEach(el => el.remove());
  const cards = document.querySelectorAll('.product-item, [data-product-name], [data-name]');
  cards.forEach(card => {
    const prodName = (card.getAttribute('data-name') || card.getAttribute('data-product-name') || '').trim();
    if (!prodName) return;
    const targetInner = card.querySelector('.p-4') || card.firstElementChild || card;
    const blockHtml = buildCardVideoBlock(prodName);
    if (blockHtml && targetInner) {
      targetInner.insertAdjacentHTML('afterbegin', blockHtml);
    }
    // বড় ফন্ট ও ডট ডট (...) রিমুভ করা
    card.querySelectorAll('.truncate').forEach(t => {
      t.classList.remove('truncate');
      t.classList.add('leading-snug');
    });
    card.querySelectorAll('h4').forEach(h => {
      h.classList.remove('text-xs');
      h.classList.add('text-sm', 'sm:text-base', 'leading-snug');
    });
  });
}

document.addEventListener('DOMContentLoaded', async () => {
  await fetchProductVideosMap();
  injectProductVideosIntoCards();
  setTimeout(injectProductVideosIntoCards, 700);
  const storeContainer = document.getElementById('storeProducts') || document.getElementById('productsContainer') || document.body;
  const obs = new MutationObserver(() => {
    clearTimeout(window._vidObsTimer);
    window._vidObsTimer = setTimeout(injectProductVideosIntoCards, 150);
  });
  obs.observe(storeContainer, { childList: true, subtree: true });
});
</script>
"""

if "injectProductVideosIntoCards" not in html:
    if "</body>" in html:
        html = html.replace("</body>", video_ui_script + "\n</body>", 1)
    else:
        html += "\n" + video_ui_script

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Re-added product video system, larger fonts, and clean non-truncated labels.")
