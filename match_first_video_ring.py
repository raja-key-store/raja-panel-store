import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো যুক্ত করা style ও script ব্লকগুলো পরিষ্কার করা
src = re.sub(r'<style>\s*@keyframes rajaOuterSpin.*?</style>\s*<script>.*?</script>', '', src, flags=re.S)

v1_style_code = '''
<style>
  @keyframes rajaV1Orbit {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }

  .raja-v1-stage {
    position: relative !important;
    width: 122px !important;
    height: 122px !important;
    min-width: 122px !important;
    min-height: 122px !important;
    aspect-ratio: 1 / 1 !important;
    margin: 12px auto 14px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    overflow: visible !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-v1-orbit-ring {
    position: absolute !important;
    inset: -8px !important;
    border-radius: 50% !important;
    border: 3px dashed rgba(255, 115, 64, 0.96) !important;
    box-shadow:
      0 0 12px rgba(255, 94, 77, 0.8),
      0 0 24px rgba(255, 159, 67, 0.45),
      inset 0 0 8px rgba(255, 94, 77, 0.35) !important;
    animation: rajaV1Orbit 5s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-v1-photo-circle {
    position: relative !important;
    width: 112px !important;
    height: 112px !important;
    min-width: 112px !important;
    min-height: 112px !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    padding: 0 !important;
    margin: 0 !important;
    border: 2.5px solid rgba(255, 120, 80, 0.75) !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.65) !important;
    z-index: 2 !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-v1-photo-circle img {
    width: 100% !important;
    height: 100% !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    object-fit: cover !important;
    object-position: center !important;
    display: block !important;
    animation: none !important;
    transform: none !important;
  }
</style>
<script>
(function() {
  function applyV1LogoRing() {
    const imgs = Array.from(document.querySelectorAll("img"));
    for (const img of imgs) {
      const s = img.getAttribute("src") || "";
      const alt = img.getAttribute("alt") || "";
      if (!s.includes("raja_logo") && !alt.toUpperCase().includes("RAJA")) continue;
      if (img.dataset.rajaV1Done) continue;
      img.dataset.rajaV1Done = "1";

      const parent = img.parentElement;
      const stage = document.createElement("div");
      stage.className = "raja-v1-stage";

      const ring = document.createElement("span");
      ring.className = "raja-v1-orbit-ring";

      const circle = document.createElement("div");
      circle.className = "raja-v1-photo-circle";
      circle.appendChild(img);

      stage.appendChild(ring);
      stage.appendChild(circle);

      if (parent && parent !== document.body) {
        parent.innerHTML = "";
        parent.style.display = "flex";
        parent.style.justifyContent = "center";
        parent.style.alignItems = "center";
        parent.style.overflow = "visible";
        parent.style.background = "transparent";
        parent.style.border = "none";
        parent.style.boxShadow = "none";
        parent.appendChild(stage);
      } else {
        document.body.prepend(stage);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyV1LogoRing);
  } else {
    applyV1LogoRing();
  }
  setTimeout(applyV1LogoRing, 300);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", v1_style_code + "\n</body>", 1)
else:
    src = src + "\n" + v1_style_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Updated to match first video style (full-bleed circle + clear spinning outer ring).")
