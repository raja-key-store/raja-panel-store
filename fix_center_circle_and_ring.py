import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো যুক্ত করা style/script ব্লকগুলো পরিষ্কার করা
src = re.sub(r'<style>\s*@keyframes raja(?:SpinRing|OnlyRingSpin).*?</style>\s*<script>.*?</script>', '', src, flags=re.S)
src = re.sub(r'<script>\s*\(function\(\)\s*\{\s*function lockLogoRoundAndStatic.*?</script>', '', src, flags=re.S)

center_ring_code = '''
<style>
  @keyframes rajaSpinSideRing {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }

  .raja-center-wrap {
    position: relative !important;
    width: 116px !important;
    height: 116px !important;
    min-width: 116px !important;
    min-height: 116px !important;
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
    inset: -6px !important;
    border-radius: 50% !important;
    border: 3px dashed #fb923c !important;
    box-shadow: 0 0 14px rgba(251, 146, 60, 0.85), 0 0 24px rgba(168, 85, 247, 0.45) !important;
    animation: rajaSpinSideRing 4.5s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-center-photo-box {
    position: relative !important;
    width: 104px !important;
    height: 104px !important;
    min-width: 104px !important;
    min-height: 104px !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    border: 2px solid rgba(255, 255, 255, 0.25) !important;
    z-index: 2 !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-center-photo-box img {
    width: 100% !important;
    height: 100% !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    object-fit: cover !important;
    display: block !important;
    animation: none !important;
    transform: none !important;
  }
</style>
<script>
(function() {
  function buildCenterLogoWithSideRing() {
    const imgs = Array.from(document.querySelectorAll("img"));
    for (const img of imgs) {
      const s = img.getAttribute("src") || "";
      const alt = img.getAttribute("alt") || "";
      if (!s.includes("raja_logo") && !alt.toUpperCase().includes("RAJA")) continue;
      if (img.dataset.rajaCenterReady) continue;
      img.dataset.rajaCenterReady = "1";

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
    document.addEventListener("DOMContentLoaded", buildCenterLogoWithSideRing);
  } else {
    buildCenterLogoWithSideRing();
  }
  setTimeout(buildCenterLogoWithSideRing, 300);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", center_ring_code + "\n</body>", 1)
else:
    src = src + "\n" + center_ring_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Centered round logo with spinning side ring applied.")
