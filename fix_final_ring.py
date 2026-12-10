with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

final_block = '''
<style id="rajaFinalRingStyle">
  @keyframes rajaOrbitSpin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  .raja-final-box {
    position: relative !important;
    width: 118px !important;
    height: 118px !important;
    margin: 12px auto 14px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    border-radius: 50% !important;
    overflow: visible !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-final-spinner {
    position: absolute !important;
    inset: -7px !important;
    border-radius: 50% !important;
    background: conic-gradient(
      from 0deg,
      rgba(255, 115, 64, 0) 0deg,
      rgba(255, 115, 64, 0.95) 70deg,
      rgba(255, 190, 60, 0.95) 140deg,
      rgba(255, 115, 64, 0.15) 210deg,
      rgba(255, 115, 64, 0.95) 290deg,
      rgba(255, 115, 64, 0) 360deg
    ) !important;
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 2.5px)) !important;
    mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 2.5px)) !important;
    animation: rajaOrbitSpin 2.4s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-final-img-wrap {
    position: relative !important;
    width: 108px !important;
    height: 108px !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    z-index: 2 !important;
    background: #090814 !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-final-img-wrap img {
    width: 100% !important;
    height: 100% !important;
    border-radius: 50% !important;
    object-fit: cover !important;
    display: block !important;
    animation: none !important;
    transform: none !important;
  }
</style>
<script id="rajaFinalRingScript">
(function() {
  function mountFinalRing() {
    const img = document.querySelector('img[src*="raja_logo"]') ||
                Array.from(document.querySelectorAll("img")).find(i => (i.alt || "").toUpperCase().includes("RAJA"));
    if (!img) return;

    document.querySelectorAll(".raja-final-box").forEach((el, idx) => {
      if (idx > 0) el.remove();
    });

    if (img.closest(".raja-final-box")) return;

    const target = img.closest(".raja-perfect-stage, .raja-v1-stage, .raja-center-wrap, .raja-logo-stage") || img.parentElement;

    const box = document.createElement("div");
    box.className = "raja-final-box";

    const spinner = document.createElement("div");
    spinner.className = "raja-final-spinner";

    const wrap = document.createElement("div");
    wrap.className = "raja-final-img-wrap";
    wrap.appendChild(img);

    box.appendChild(spinner);
    box.appendChild(wrap);

    if (target && target !== document.body) {
      target.replaceWith(box);
    } else {
      document.body.prepend(box);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountFinalRing);
  } else {
    mountFinalRing();
  }
  setTimeout(mountFinalRing, 300);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", final_block + "\n</body>", 1)
else:
    src = src + "\n" + final_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Final ring mounted.")
