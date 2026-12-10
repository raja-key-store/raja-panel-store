import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো যুক্ত করা style ও script ব্লকগুলো পরিষ্কার করা
src = re.sub(r'<style id="rajaFinalRingStyle">.*?</style>\s*<script id="rajaFinalRingScript">.*?</script>', '', src, flags=re.S)
src = re.sub(r'<style>\s*@keyframes raja(?:SmoothOrbit|OrbitSpin|V1Orbit|OuterSpin|SpinSideRing|OnlyRingSpin|SpinRing).*?</style>\s*<script>.*?</script>', '', src, flags=re.S)

combined_component = '''
<style id="rajaCombinedLogoRingStyle">
  @keyframes rajaCombinedSpin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  .raja-combined-unit {
    position: relative !important;
    width: 122px !important;
    height: 122px !important;
    min-width: 122px !important;
    min-height: 122px !important;
    max-width: 122px !important;
    max-height: 122px !important;
    margin: 14px auto 16px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    border-radius: 50% !important;
    overflow: visible !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    transform: none !important;
    animation: none !important;
  }

  .raja-combined-ring {
    position: absolute !important;
    inset: -7px !important;
    border-radius: 50% !important;
    background: conic-gradient(
      from 0deg,
      rgba(255, 115, 64, 0.08) 0deg,
      rgba(255, 115, 64, 0.98) 75deg,
      rgba(255, 195, 75, 0.98) 145deg,
      rgba(168, 85, 247, 0.35) 215deg,
      rgba(255, 115, 64, 0.95) 295deg,
      rgba(255, 115, 64, 0.08) 360deg
    ) !important;
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 2.5px)) !important;
    mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 2.5px)) !important;
    filter: drop-shadow(0 0 10px rgba(255, 125, 65, 0.8)) !important;
    transform-origin: 50% 50% !important;
    animation: rajaCombinedSpin 2.6s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-combined-photo-frame {
    position: relative !important;
    width: 112px !important;
    height: 112px !important;
    min-width: 112px !important;
    min-height: 112px !important;
    max-width: 112px !important;
    max-height: 112px !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    padding: 0 !important;
    margin: 0 !important;
    background: #090814 !important;
    border: 2px solid rgba(255, 145, 80, 0.75) !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.65) !important;
    transform: none !important;
    animation: none !important;
    z-index: 2 !important;
  }

  .raja-combined-photo-frame img {
    width: 100% !important;
    height: 100% !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    object-fit: cover !important;
    object-position: center !important;
    display: block !important;
    transform: none !important;
    animation: none !important;
  }
</style>
<script id="rajaCombinedLogoRingScript">
(function() {
  function renderCombinedLogoAndRing() {
    const imgs = Array.from(document.querySelectorAll("img")).filter((img) => {
      const srcAttr = img.getAttribute("src") || "";
      const altAttr = (img.getAttribute("alt") || "").toUpperCase();
      return srcAttr.includes("raja_logo") || altAttr.includes("RAJA");
    });

    if (!imgs.length) return;

    // একাধিক কপি তৈরি হয়ে থাকলে একটিমাত্র রাখি
    document.querySelectorAll(".raja-combined-unit").forEach((el, idx) => {
      if (idx > 0) el.remove();
    });

    const mainImg = imgs[0];
    // অতিরিক্ত ডুপ্লিকেট ইমেজ থাকলে সরাই
    imgs.slice(1).forEach((extraImg) => {
      const extraWrap = extraImg.closest(".raja-final-box, .raja-perfect-stage, .raja-v1-stage, .raja-center-wrap, .raja-logo-stage");
      if (extraWrap) extraWrap.remove();
      else extraImg.remove();
    });

    if (mainImg.closest(".raja-combined-unit")) return;

    const oldContainer = mainImg.closest(
      ".raja-final-box, .raja-perfect-stage, .raja-v1-stage, .raja-center-wrap, .raja-logo-stage, [class*='logo'], [class*='avatar'], [class*='circle'], [class*='badge']"
    ) || mainImg.parentElement;

    const unit = document.createElement("div");
    unit.className = "raja-combined-unit";

    const ring = document.createElement("div");
    ring.className = "raja-combined-ring";

    const frame = document.createElement("div");
    frame.className = "raja-combined-photo-frame";
    frame.appendChild(mainImg);

    unit.appendChild(ring);
    unit.appendChild(frame);

    if (oldContainer && oldContainer !== document.body && oldContainer !== document.documentElement) {
      oldContainer.replaceWith(unit);
    } else {
      document.body.prepend(unit);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderCombinedLogoAndRing);
  } else {
    renderCombinedLogoAndRing();
  }
  setTimeout(renderCombinedLogoAndRing, 250);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", combined_component + "\n</body>", 1)
else:
    src = src + "\n" + combined_component

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Combined photo + rotating ring component applied cleanly.")
