import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো যুক্ত করা style/script ব্লক পরিষ্কার করা
src = re.sub(r'<style>\s*@keyframes rajaSpinSideRing.*?</style>\s*<script>.*?</script>', '', src, flags=re.S)

fit_ring_code = '''
<style>
  @keyframes rajaOuterSpin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }

  .raja-center-wrap {
    position: relative !important;
    width: 124px !important;
    height: 124px !important;
    min-width: 124px !important;
    min-height: 124px !important;
    aspect-ratio: 1 / 1 !important;
    margin: 10px auto 14px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    overflow: visible !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-side-ring {
    position: absolute !important;
    inset: -7px !important;
    border-radius: 50% !important;
    border: 3px dashed #fb923c !important;
    box-shadow: 0 0 14px rgba(251, 146, 60, 0.85), 0 0 22px rgba(236, 72, 153, 0.45) !important;
    animation: rajaOuterSpin 4s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-center-photo-box {
    position: relative !important;
    width: 108px !important;
    height: 108px !important;
    min-width: 108px !important;
    min-height: 108px !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    background: #090814 !important;
    border: 2px solid rgba(251, 191, 36, 0.55) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 4px !important;
    z-index: 2 !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-center-photo-box img {
    width: 100% !important;
    height: 100% !important;
    max-width: 100% !important;
    max-height: 100% !important;
    border-radius: 50% !important;
    object-fit: contain !important;
    display: block !important;
    animation: none !important;
    transform: none !important;
  }
</style>
<script>
(function() {
  function applyFitLogoAndRing() {
    const imgs = Array.from(document.querySelectorAll("img"));
    for (const img of imgs) {
      const s = img.getAttribute("src") || "";
      const alt = img.getAttribute("alt") || "";
      if (!s.includes("raja_logo") && !alt.toUpperCase().includes("RAJA")) continue;
      if (img.dataset.rajaFitApplied) continue;
      img.dataset.rajaFitApplied = "1";

      const parent = img.parentElement;
      const wrap = document.createElement("div");
      wrap.className = "raja-center-wrap";

      const ring = document.createElement("span");
      ring.className = "raja-side-ring";

      const photoBox = document.createElement("div");
      photoBox.className = "raja-center-photo-box";
      photoBox.appendChild(img);

      wrap.appendChild(ring);
      wrap.appendChild(photoBox);

      if (parent && parent !== document.body) {
        parent.innerHTML = "";
        parent.style.display = "flex";
        parent.style.justifyContent = "center";
        parent.style.alignItems = "center";
        parent.style.overflow = "visible";
        parent.style.background = "transparent";
        parent.style.border = "none";
        parent.style.boxShadow = "none";
        parent.appendChild(wrap);
      } else {
        document.body.prepend(wrap);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyFitLogoAndRing);
  } else {
    applyFitLogoAndRing();
  }
  setTimeout(applyFitLogoAndRing, 300);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", fit_ring_code + "\n</body>", 1)
else:
    src = src + "\n" + fit_ring_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Fit logo & clear outer spinning ring updated.")
