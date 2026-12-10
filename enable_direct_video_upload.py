import os

os.makedirs(os.path.join("static", "uploads", "videos"), exist_ok=True)

# 1. app.py-তে /api/upload_product_video রাউট যুক্ত করা
with open("app.py", "r", encoding="utf-8") as f:
    app_src = f.read()

start_tag = "# === DIRECT VIDEO UPLOAD BLOCK ==="
end_tag = "# === END DIRECT VIDEO UPLOAD BLOCK ==="
while start_tag in app_src and end_tag in app_src:
    s = app_src.find(start_tag)
    e = app_src.find(end_tag, s) + len(end_tag)
    app_src = app_src[:s] + app_src[e:]

upload_route = f"""{start_tag}
import re as _re_vid
import uuid as _uuid_vid
from werkzeug.utils import secure_filename as _secure_fn

@app.route("/api/upload_product_video", methods=["POST"])
def api_upload_product_video():
    if "video" not in request.files:
        return jsonify({{"status": "error", "message": "No video file selected"}}), 400
    f = request.files["video"]
    if not f or not f.filename:
        return jsonify({{"status": "error", "message": "Empty file"}}), 400
    orig = _secure_fn(f.filename)
    ext = os.path.splitext(orig)[1].lower()
    if ext not in (".mp4", ".webm", ".mov", ".m4v", ".ogg"):
        ext = ".mp4"
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads", "videos")
    os.makedirs(out_dir, exist_ok=True)
    fname = f"vid_{{ _uuid_vid.uuid4().hex[:12] }}{{ext}}"
    fpath = os.path.join(out_dir, fname)
    f.save(fpath)
    vid_url = f"/static/uploads/videos/{{fname}}"
    return jsonify({{"status": "success", "video_url": vid_url, "message": "Video uploaded"}})
{end_tag}
"""

if 'if __name__ == "__main__":' in app_src:
    app_src = app_src.replace('if __name__ == "__main__":', upload_route + '\n\nif __name__ == "__main__":', 1)
else:
    app_src = app_src + "\n" + upload_route

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app_src)

# 2. templates/index.html-এ prompt বদলে সরাসরি File Picker + Upload করা
with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

upload_ui_and_js = """
<input type="file" id="raja-video-file-input" accept="video/*" class="hidden" />
<div id="raja-uploading-toast" class="hidden fixed bottom-24 left-1/2 -translate-x-1/2 z-[98] px-4 py-2 rounded-full bg-cyan-500/20 border border-cyan-400/50 text-cyan-200 text-xs font-bold backdrop-blur">
  Uploading video...
</div>

<script>
(function() {
  let pendingVideoProduct = "";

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
          if (typeof window.setProductMediaUrl === "function") {
            window.setProductMediaUrl(pendingVideoProduct, data.video_url);
          }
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
})();
</script>
"""

if "raja-video-file-input" not in html:
    if "</body>" in html:
        html = html.replace("</body>", upload_ui_and_js + "\n</body>", 1)
    else:
        html = html + upload_ui_and_js

html = html.replace(">\n            + Add Video\n          </button>", ">\n            Upload Video\n          </button>")
html = html.replace(">+ Add Video</button>", ">Upload Video</button>")

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Direct video file upload system enabled.")
