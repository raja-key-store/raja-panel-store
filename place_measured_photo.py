import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# আগের যুক্ত করা রিং-অনলি বা পুরনো রিং ব্লকগুলো পরিষ্কার করা
src = re.sub(r'<style id="rajaRingOnlyStyle">.*?</style>\s*<script id="rajaRingOnlyScript">.*?</script>', '', src, flags=re.S)
src = re.sub(r'<style id="rajaCombinedLogoRingStyle">.*?</style>\s*<script id="rajaCombinedLogoRingScript">.*?</script>', '', src, flags=re.S)
src = re.sub(r'<style id="rajaFinalRingStyle">.*?</style>\s*<script id="rajaFinalRingScript">.*?</script>', '', src, flags=re.S)

measured_block = '''
<style id="rajaMeasuredLogoStyle">
  @keyframes rajaMeasuredRingSpin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  /* ঘূর্ণায়মান রিংয়ের মোট মাপ: 120px x 120px */
  .raja-measured-stage {
    position: relative !important;
    width: 120px !important;
    height: 120px !important;
    min-width: 120px !important;
    min-height: 120px !important;
    max-width: 120px !important;
    max-height: 120px !important;
    margin: 14px auto 16px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    border-radius: 50% !important;
    background: transparent !important;
    overflow: visible !important;
    transform: none !important;
    animation: none !important;
  }

  /* বাইরের রিং */
  .raja-measured-ring {
    position: absolute !important;
    inset: 0 !important;
    width: 100% !important;
    height: 100% !important;
    border-radius: 50% !important;
    background: conic-gradient(
      from 0deg,
      rgba(255, 115, 64, 0.06) 0deg,
      rgba(255, 115, 64, 0.98) 80deg,
      rgba(255, 195, 75, 0.98) 150deg,
      rgba(168, 85, 247, 0.32) 220deg,
      rgba(255, 115, 64, 0.95) 300deg,
      rgba(255, 115, 64, 0.06) 360deg
    ) !important;
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 4px), #000 calc(100% - 3px)) !important;
    mask: radial-gradient(farthest-side, transparent calc(100% - 4px), #000 calc(100% - 3px)) !important;
    filter: drop-shadow(0 0 11px rgba(255, 125, 65, 0.8)) !important;
    transform-origin: 50% 50% !important;
    animation: rajaMeasuredRingSpin 2.5s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  /* রিংয়ের ভেতরের ফাঁকা জায়গা মেপে ছবিটির মাপ ঠিক রাখা (120px রিংয়ের ভেতরে 104px গোল) */
  .raja-measured-core {
    position: relative !important;
    width: 104px !important;
    height: 104px !important;
    min-width: 104px !important;
    min-height: 104px !important;
    max-width: 104px !important;
    max-height: 104px !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    padding: 0 !important;
    margin: 0 !important;
    background: #090814 !important;
    box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.14) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    transform: none !important;
    animation: none !important;
    z-index: 2 !important;
  }

  .raja-measured-core img {
    width: 100% !important;
    height: 100% !important;
    border-radius: 50% !important;
    object-fit: cover !important;
    object-position: center center !important;
    display: block !important;
    transform: none !important;
    animation: none !important;
  }
</style>
<script id="rajaMeasuredLogoScript">
(function() {
  function mountMeasuredLogo() {
    document.querySelectorAll(".raja-measured-stage").forEach((el, idx) => {
      if (idx > 0) el.remove();
    });

    let img = document.querySelector('img[src*="raja_logo"]');
    if (!img) {
      img = document.createElement("img");
      img.src = "/static/raja_logo.jpg";
      img.alt = "RAJA KEY STORE";
    }

    const existingStage = document.querySelector(".raja-ring-only-stage");
    const host = existingStage
      ? (existingStage.parentElement && existingStage.parentElement !== document.body ? existingStage.parentElement : existingStage)
      : (img.closest("[class*='logo'], [class*='avatar'], [class*='circle'], [class*='badge']") || img.parentElement);

    const stage = document.createElement("div");
    stage.className = "raja-measured-stage";

    const ring = document.createElement("div");
    ring.className = "raja-measured-ring";

    const core = document.createElement("div");
    core.className = "raja-measured-core";
    core.appendChild(img);

    stage.appendChild(ring);
    stage.appendChild(core);

    if (host && host !== document.body && host !== document.documentElement) {
      host.innerHTML = "";
      host.style.display = "flex";
      host.style.alignItems = "center";
      host.style.justifyContent = "center";
      host.style.background = "transparent";
      host.style.border = "none";
      host.style.boxShadow = "none";
      host.appendChild(stage);
    } else if (existingStage) {
      existingStage.replaceWith(stage);
    } else {
      document.body.prepend(stage);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountMeasuredLogo);
  } else {
    mountMeasuredLogo();
  }
  setTimeout(mountMeasuredLogo, 250);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", measured_block + "\n</body>", 1)
else:
    src = src + "\n" + measured_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Measured circular photo centered inside spinning ring.")
