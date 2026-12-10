import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো যুক্ত করা style ও script ব্লকগুলো পরিষ্কার করা
src = re.sub(r'<style id="rajaCombinedLogoRingStyle">.*?</style>\s*<script id="rajaCombinedLogoRingScript">.*?</script>', '', src, flags=re.S)
src = re.sub(r'<style id="rajaFinalRingStyle">.*?</style>\s*<script id="rajaFinalRingScript">.*?</script>', '', src, flags=re.S)
src = re.sub(r'<style>\s*@keyframes raja(?:SmoothOrbit|OrbitSpin|V1Orbit|OuterSpin|SpinSideRing|OnlyRingSpin|SpinRing).*?</style>\s*<script>.*?</script>', '', src, flags=re.S)

ring_only_block = '''
<style id="rajaRingOnlyStyle">
  @keyframes rajaRingOnlySpin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  .raja-ring-only-stage {
    position: relative !important;
    width: 116px !important;
    height: 116px !important;
    min-width: 116px !important;
    min-height: 116px !important;
    margin: 14px auto 16px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    border-radius: 50% !important;
    background: transparent !important;
    overflow: visible !important;
  }

  .raja-ring-only-spinner {
    width: 100% !important;
    height: 100% !important;
    border-radius: 50% !important;
    background: conic-gradient(
      from 0deg,
      rgba(255, 115, 64, 0.05) 0deg,
      rgba(255, 115, 64, 0.98) 80deg,
      rgba(255, 195, 75, 0.98) 150deg,
      rgba(168, 85, 247, 0.3) 220deg,
      rgba(255, 115, 64, 0.95) 300deg,
      rgba(255, 115, 64, 0.05) 360deg
    ) !important;
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 4px), #000 calc(100% - 3px)) !important;
    mask: radial-gradient(farthest-side, transparent calc(100% - 4px), #000 calc(100% - 3px)) !important;
    filter: drop-shadow(0 0 12px rgba(255, 125, 65, 0.85)) !important;
    animation: rajaRingOnlySpin 2.4s linear infinite !important;
    pointer-events: none !important;
  }

  .raja-ring-only-stage img[src*="raja_logo"],
  .raja-ring-only-stage .raja-combined-photo-frame,
  .raja-ring-only-stage .raja-final-img-wrap {
    display: none !important;
  }
</style>
<script id="rajaRingOnlyScript">
(function() {
  function showOnlySpinningRing() {
    const imgs = Array.from(document.querySelectorAll("img")).filter((img) => {
      const s = img.getAttribute("src") || "";
      const alt = (img.getAttribute("alt") || "").toUpperCase();
      return s.includes("raja_logo") || alt.includes("RAJA");
    });

    if (!imgs.length) return;

    document.querySelectorAll(".raja-ring-only-stage").forEach((el, idx) => {
      if (idx > 0) el.remove();
    });

    const targetImg = imgs[0];
    if (targetImg.closest(".raja-ring-only-stage")) {
      targetImg.remove();
      return;
    }

    const host = targetImg.closest(
      ".raja-combined-unit, .raja-final-box, .raja-perfect-stage, .raja-v1-stage, .raja-center-wrap, .raja-logo-stage, [class*='logo'], [class*='avatar'], [class*='circle'], [class*='badge']"
    ) || targetImg.parentElement;

    const stage = document.createElement("div");
    stage.className = "raja-ring-only-stage";

    const spinner = document.createElement("div");
    spinner.className = "raja-ring-only-spinner";
    stage.appendChild(spinner);

    if (host && host !== document.body && host !== document.documentElement) {
      host.innerHTML = "";
      host.style.display = "flex";
      host.style.alignItems = "center";
      host.style.justifyContent = "center";
      host.style.background = "transparent";
      host.style.border = "none";
      host.style.boxShadow = "none";
      host.appendChild(stage);
    } else {
      targetImg.replaceWith(stage);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", showOnlySpinningRing);
  } else {
    showOnlySpinningRing();
  }
  setTimeout(showOnlySpinningRing, 250);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", ring_only_block + "\n</body>", 1)
else:
    src = src + "\n" + ring_only_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Photo removed; only spinning ring kept.")
