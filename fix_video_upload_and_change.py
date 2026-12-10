import os
import sqlite3

# 1. SQLite টেবিলগুলোতে video_url কলাম যুক্ত করা
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    for tbl in ["products", "products_catalog"]:
        try:
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
            if cols and "video_url" not in cols:
                conn.execute(f"ALTER TABLE {tbl} ADD COLUMN video_url TEXT DEFAULT ''")
        except Exception:
            pass
    conn.commit()
    conn.close()

# 2. app.py-তে /api/product_videos ও /api/set_product_video রাউট যুক্ত করা
with open("app.py", "r", encoding="utf-8") as f:
    app_src = f.read()

start_tag = "# === PRODUCT VIDEO PERSISTENCE BLOCK ==="
end_tag = "# === END PRODUCT VIDEO PERSISTENCE BLOCK ==="
while start_tag in app_src and end_tag in app_src:
    s = app_src.find(start_tag)
    e = app_src.find(end_tag, s) + len(end_tag)
    app_src = app_src[:s] + app_src[e:]

vid_routes = f"""{start_tag}
def _ensure_video_cols(conn):
    for tbl in ("products", "products_catalog"):
        try:
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({{tbl}})").fetchall()]
            if cols and "video_url" not in cols:
                conn.execute(f"ALTER TABLE {{tbl}} ADD COLUMN video_url TEXT DEFAULT ''")
        except Exception:
            pass

@app.route("/api/product_videos", methods=["GET"])
def api_get_product_videos():
    conn = get_db()
    _ensure_video_cols(conn)
    mapping = {{}}
    try:
        rows = conn.execute("SELECT name, video_url FROM products WHERE video_url IS NOT NULL AND TRIM(video_url) != ''").fetchall()
        for r in rows:
            p_name = (r["name"] or "").strip()
            v_url = (r["video_url"] or "").strip()
            if p_name and v_url:
                mapping[p_name] = v_url
    except Exception:
        pass
    try:
        rows = conn.execute("SELECT product_name AS name, video_url FROM products_catalog WHERE video_url IS NOT NULL AND TRIM(video_url) != ''").fetchall()
        for r in rows:
            p_name = (r["name"] or "").strip()
            v_url = (r["video_url"] or "").strip()
            if p_name and v_url:
                mapping[p_name] = v_url
    except Exception:
        pass
    conn.close()
    return jsonify({{"status": "success", "videos": mapping}})

@app.route("/api/set_product_video", methods=["POST"])
def api_set_product_video():
    data = request.json or {{}}
    prod_name = (data.get("product_name") or "").strip()
    vid_url = (data.get("video_url") or "").strip()
    if not prod_name:
        return jsonify({{"status": "error", "message": "Product name required"}}), 400
    conn = get_db()
    _ensure_video_cols(conn)
    try:
        conn.execute("UPDATE products SET video_url = ? WHERE name = ?", (vid_url, prod_name))
    except Exception:
        pass
    try:
        conn.execute("UPDATE products_catalog SET video_url = ? WHERE product_name = ?", (vid_url, prod_name))
    except Exception:
        pass
    conn.commit()
    conn.close()
    return jsonify({{"status": "success", "product_name": prod_name, "video_url": vid_url}})
{end_tag}
"""

if 'if __name__ == "__main__":' in app_src:
    app_src = app_src.replace('if __name__ == "__main__":', vid_routes + '\n\nif __name__ == "__main__":', 1)
else:
    app_src = app_src + "\n" + vid_routes

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app_src)

# 3. templates/index.html-এর পুরোনো renderProductMediaBlock ও upload স্ক্রিপ্ট বদলে নতুন স্ক্রিপ্ট বসানো
with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

marker = 'if (typeof window.renderProductMediaBlock !== "function") {'
while marker in html:
    s = html.find(marker)
    script_start = html.rfind("<script>", 0, s)
    script_end = html.find("</script>", s)
    if script_start != -1 and script_end != -1:
        html = html[:script_start] + html[script_end + len("</script>"):]
    else:
        break

upload_marker = "let pendingVideoProduct = \"\";"
while upload_marker in html:
    s = html.find(upload_marker)
    script_start = html.rfind("<script>", 0, s)
    script_end = html.find("</script>", s)
    if script_start != -1 and script_end != -1:
        html = html[:script_start] + html[script_end + len("</script>"):]
    else:
        break

new_video_bundle = """
<script>
(function() {
  let pendingVideoProduct = "";
  window.rajaServerVideos = window.rajaServerVideos || {};

  window.getProductMediaMap = function() {
    let localMap = {};
    try {
      localMap = JSON.parse(localStorage.getItem("raja_product_media_v1") || "{}");
    } catch (e) {}
    return Object.assign({}, localMap, window.rajaServerVideos || {});
  };

  window.toEmbedVideoUrl = function(url) {
    if (!url) return "";
    const u = url.trim();
    const ytMatch = u.match(/(?:youtube\\.com\\/(?:watch\\?v=|shorts\\/|embed\\/)|youtu\\.be\\/)([A-Za-z0-9_-]{6,})/);
    if (ytMatch) return "https://www.youtube.com/embed/" + ytMatch[1];
    return u;
  };

  window.buildVideoInnerHtml = function(prodName, rawUrl) {
    const safeName = JSON.stringify(prodName || "");
    if (!rawUrl) {
      return `
        <div class="rounded-xl bg-[#090814] border border-purple-500/25 p-3 flex items-center justify-between gap-2">
          <div class="text-[11px] text-gray-400 flex items-center gap-2 min-w-0">
            <i class="fa-solid fa-video text-cyan-400 shrink-0"></i>
            <span class="truncate">No video set yet for ${prodName}</span>
          </div>
          <button type="button" onclick='promptSetProductVideo(${safeName}, "")' class="px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-300 text-[10px] font-bold shrink-0">
            Upload Video
          </button>
        </div>
      `;
    }
    const embedUrl = window.toEmbedVideoUrl(rawUrl);
    const playerHtml = embedUrl.includes("youtube.com/embed/")
      ? `<div class="aspect-video w-full"><iframe src="${embedUrl}" class="w-full h-full" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div>`
      : `<video src="${rawUrl}" controls playsinline preload="metadata" class="w-full max-h-56 object-cover bg-black block"></video>`;

    return `
      <div class="rounded-xl overflow-hidden bg-black border border-purple-500/30">
        ${playerHtml}
        <div class="px-3 py-2 bg-[#0c0a1d] border-t border-purple-500/20 flex items-center justify-between gap-2">
          <span class="text-[10px] text-emerald-300 font-bold truncate"><i class="fa-solid fa-circle-play mr-1"></i> ${prodName}</span>
          <div class="flex items-center gap-1.5 shrink-0">
            <button type="button" onclick='promptSetProductVideo(${safeName}, ${JSON.stringify(rawUrl)})' class="px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-300 text-[10px] font-bold">
              Change Video
            </button>
            <button type="button" onclick='setProductMediaUrl(${safeName}, "")' class="px-2 py-1 rounded-lg bg-rose-500/15 border border-rose-400/40 text-rose-300 text-[10px] font-bold">
              Remove
            </button>
          </div>
        </div>
      </div>
    `;
  };

  window.refreshProductCardMediaDom = function(prodName, url) {
    const cleanUrl = (url || "").trim();
    const target = (prodName || "").trim();
    document.querySelectorAll(".product-item").forEach(card => {
      const cname = (card.getAttribute("data-name") || "").trim();
      if (cname === target) {
        const slot = card.querySelector(".raja-video-slot");
        if (slot) {
          slot.innerHTML = window.buildVideoInnerHtml(prodName, cleanUrl);
        }
      }
    });
  };

  window.setProductMediaUrl = async function(prodName, url) {
    const cleanUrl = (url || "").trim();
    let map = {};
    try { map = JSON.parse(localStorage.getItem("raja_product_media_v1") || "{}"); } catch (e) {}
    if (cleanUrl) {
      map[prodName] = cleanUrl;
      window.rajaServerVideos[prodName] = cleanUrl;
    } else {
      delete map[prodName];
      delete window.rajaServerVideos[prodName];
    }
    try { localStorage.setItem("raja_product_media_v1", JSON.stringify(map)); } catch (e) {}

    window.refreshProductCardMediaDom(prodName, cleanUrl);
    if (typeof renderStore === "function") {
      try { renderStore(); } catch (e) {}
    }
    window.refreshProductCardMediaDom(prodName, cleanUrl);

    try {
      await fetch("/api/set_product_video", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_name: prodName, video_url: cleanUrl })
      });
    } catch (e) {}
  };

  window.renderProductMediaBlock = function(grp, idx) {
    const map = window.getProductMediaMap();
    const rawUrl = (grp && (grp.video_url || grp.preview_video)) || map[grp.name] || "";
    return `<div class="mt-3 raja-video-slot">${window.buildVideoInnerHtml(grp.name, rawUrl)}</div>`;
  };

  window.promptSetProductVideo = function(prodName, currentUrl) {
    pendingVideoProduct = prodName || "";
    const inp = document.getElementById("raja-video-file-input");
    if (!inp) return;
    inp.value = "";
    inp.onchange = async function() {
      const file = inp.files && inp.files[0];
      if (!file) return;
      const toast = document.getElementById("raja-uploading-toast");
      if (toast) {
        toast.textContent = "Uploading " + file.name + "...";
        toast.classList.remove("hidden");
      }
      try {
        const fd = new FormData();
        fd.append("video", file);
        const res = await fetch("/api/upload_product_video", {
          method: "POST",
          body: fd
        });
        const data = await res.json();
        if (data.status === "success" && data.video_url) {
          await window.setProductMediaUrl(pendingVideoProduct, data.video_url);
          if (typeof showToast === "function") showToast("Video uploaded!");
        } else {
          alert(data.message || "Video upload failed");
        }
      } catch (err) {
        alert("Upload error");
      } finally {
        if (toast) toast.classList.add("hidden");
      }
    };
    inp.click();
  };

  window.openProductAction = function(prodName, kind, directUrl) {
    const storageKey = "raja_product_links_v1";
    let links = {};
    try { links = JSON.parse(localStorage.getItem(storageKey) || "{}"); } catch (e) {}
    const item = links[prodName] || {};
    let url = (directUrl || "").trim() || (kind === "setup" ? item.setup : item.feedback) || "";
    if (!url) {
      const label = kind === "setup" ? "Panel File + Setup Link" : "Video / Feedback Link";
      const entered = prompt(prodName + " — enter " + label + " (https://...):", "");
      if (entered && entered.trim()) {
        url = entered.trim();
        links[prodName] = {
          setup: kind === "setup" ? url : (item.setup || ""),
          feedback: kind === "feedback" ? url : (item.feedback || "")
        };
        localStorage.setItem(storageKey, JSON.stringify(links));
      } else {
        return;
      }
    }
    window.open(url, "_blank", "noopener,noreferrer");
  };

  async function syncVideosFromServer() {
    try {
      const res = await fetch("/api/product_videos");
      const data = await res.json();
      if (data && data.status === "success" && data.videos) {
        window.rajaServerVideos = data.videos;
        Object.keys(data.videos).forEach(k => {
          window.refreshProductCardMediaDom(k, data.videos[k]);
        });
        if (typeof renderStore === "function") {
          try { renderStore(); } catch (e) {}
        }
      }
    } catch (e) {}
  }

  document.addEventListener("DOMContentLoaded", () => {
    syncVideosFromServer();
    setTimeout(syncVideosFromServer, 700);
  });
})();
</script>
"""

if "window.refreshProductCardMediaDom" not in html:
    if "</body>" in html:
        html = html.replace("</body>", new_video_bundle + "\n</body>", 1)
    else:
        html = html + new_video_bundle

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Video upload, instant card player, Change Video & DB sync fixed.")
