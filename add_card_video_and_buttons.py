with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

target = """              <div class="grid grid-cols-2 gap-2 mt-3">
                ${feats.map(f => `<div class="bg-[#0e152b] border border-cyan-500/30 rounded-lg px-2.5 py-1.5 text-xs text-gray-200 flex items-center gap-1.5"><i class="fa-solid fa-bolt text-amber-400"></i> ${f.trim()}</div>`).join('')}
              </div>
              <button onclick="togglePlans(${idx})" class="w-full mt-3 py-3 rounded-xl btn-gradient text-white font-extrabold text-xs tracking-wider shadow-lg">
                PURCHASE KEY
              </button>"""

replacement = """              <div class="grid grid-cols-2 gap-2 mt-3">
                ${feats.map(f => `<div class="bg-[#0e152b] border border-cyan-500/30 rounded-lg px-2.5 py-1.5 text-xs text-gray-200 flex items-center gap-1.5"><i class="fa-solid fa-bolt text-amber-400"></i> ${f.trim()}</div>`).join('')}
              </div>
              ${renderProductMediaBlock(grp, idx)}
              <div class="grid grid-cols-2 gap-2.5 mt-3">
                <button type="button" onclick='openProductAction(${JSON.stringify(grp.name)}, "setup", ${JSON.stringify(grp.setup_url || grp.panel_url || "")})' class="py-2.5 px-2 rounded-xl bg-[#091a24] border border-teal-400/50 hover:border-teal-300 text-teal-300 font-extrabold text-[11px] tracking-wide flex items-center justify-center gap-1.5">
                  PANEL FILE+SET UP
                </button>
                <button type="button" onclick='openProductAction(${JSON.stringify(grp.name)}, "feedback", ${JSON.stringify(grp.feedback_url || grp.video_url || "")})' class="py-2.5 px-2 rounded-xl bg-[#1b0918] border border-rose-500/50 hover:border-rose-400 text-rose-300 font-extrabold text-[11px] tracking-wide flex items-center justify-center gap-1.5">
                  VIDEO / FEEDBACK
                </button>
              </div>
              <button onclick="togglePlans(${idx})" class="w-full mt-3 py-3 rounded-xl btn-gradient text-white font-extrabold text-xs tracking-wider shadow-lg">
                PURCHASE KEY
              </button>"""

if target in html:
    html = html.replace(target, replacement, 1)

helper_script = """
<script>
if (typeof window.renderProductMediaBlock !== "function") {
  window.getProductMediaMap = function() {
    try {
      return JSON.parse(localStorage.getItem("raja_product_media_v1") || "{}");
    } catch (e) {
      return {};
    }
  };
  window.setProductMediaUrl = function(prodName, url) {
    const map = window.getProductMediaMap();
    if (url && url.trim()) {
      map[prodName] = url.trim();
    } else {
      delete map[prodName];
    }
    localStorage.setItem("raja_product_media_v1", JSON.stringify(map));
    if (typeof renderStore === "function") renderStore();
  };
  window.toEmbedVideoUrl = function(url) {
    if (!url) return "";
    const u = url.trim();
    const ytMatch = u.match(/(?:youtube\\.com\\/(?:watch\\?v=|shorts\\/|embed\\/)|youtu\\.be\\/)([A-Za-z0-9_-]{6,})/);
    if (ytMatch) return "https://www.youtube.com/embed/" + ytMatch[1];
    return u;
  };
  window.renderProductMediaBlock = function(grp, idx) {
    const map = window.getProductMediaMap();
    const rawUrl = (grp && (grp.video_url || grp.preview_video)) || map[grp.name] || "";
    if (!rawUrl) {
      return `
        <div class="mt-3 rounded-xl bg-[#090814] border border-purple-500/25 p-3 flex items-center justify-between gap-2">
          <div class="text-[11px] text-gray-400 flex items-center gap-2">
            <i class="fa-solid fa-video text-cyan-400"></i>
            <span>No video set yet for ${grp.name}</span>
          </div>
          <button type="button" onclick='promptSetProductVideo(${JSON.stringify(grp.name)}, "")' class="px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-300 text-[10px] font-bold shrink-0">
            + Add Video
          </button>
        </div>
      `;
    }
    const embedUrl = window.toEmbedVideoUrl(rawUrl);
    if (embedUrl.includes("youtube.com/embed/")) {
      return `
        <div class="mt-3 rounded-xl overflow-hidden bg-black border border-purple-500/30">
          <div class="aspect-video w-full">
            <iframe src="${embedUrl}" class="w-full h-full" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
          </div>
        </div>
      `;
    }
    return `
      <div class="mt-3 rounded-xl overflow-hidden bg-black border border-purple-500/30">
        <video src="${rawUrl}" controls preload="metadata" class="w-full max-h-56 object-cover bg-black"></video>
      </div>
    `;
  };
  window.promptSetProductVideo = function(prodName, currentUrl) {
    const val = prompt("Enter video URL (.mp4 or YouTube link) for " + prodName + ":", currentUrl || "");
    if (val !== null) {
      window.setProductMediaUrl(prodName, val);
    }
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
}
</script>
"""

if "window.openProductAction" not in html:
    if "</body>" in html:
        html = html.replace("</body>", helper_script + "\n</body>", 1)
    else:
        html = html + helper_script

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Product video player + PANEL FILE+SET UP & VIDEO / FEEDBACK buttons added.")
