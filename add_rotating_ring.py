with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

ring_code = '''
<style>
  @keyframes rajaSpinRing {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }

  .raja-ring-wrapper {
    position: relative !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    overflow: visible !important;
  }

  .raja-ring-spinner {
    position: absolute !important;
    inset: -7px !important;
    border-radius: 50% !important;
    border: 2.5px dashed rgba(251, 146, 60, 0.92) !important;
    box-shadow: 0 0 12px rgba(249, 115, 22, 0.55), inset 0 0 8px rgba(168, 85, 247, 0.35) !important;
    animation: rajaSpinRing 6s linear infinite !important;
    pointer-events: none !important;
    z-index: 2 !important;
  }

  .raja-ring-wrapper img[src*="raja_logo"],
  .raja-ring-wrapper .raja-circle-logo-img {
    position: relative !important;
    z-index: 3 !important;
    width: 100% !important;
    height: 100% !important;
    border-radius: 50% !important;
    object-fit: cover !important;
  }
</style>
<script>
(function() {
  function attachSpinningRing() {
    const imgs = Array.from(document.querySelectorAll("img"));
    for (const img of imgs) {
      const s = img.getAttribute("src") || "";
      const alt = img.getAttribute("alt") || "";
      if (s.includes("raja_logo") || alt.toUpperCase().includes("RAJA")) {
        const container = img.parentElement;
        if (!container || container.dataset.rajaRingAdded) continue;
        container.dataset.rajaRingAdded = "1";
        container.classList.add("raja-ring-wrapper");

        const ring = document.createElement("span");
        ring.className = "raja-ring-spinner";
        container.insertBefore(ring, img);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", attachSpinningRing);
  } else {
    attachSpinningRing();
  }
  setTimeout(attachSpinningRing, 400);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", ring_code + "\n</body>", 1)
else:
    src = src + "\n" + ring_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Rotating circular ring added to RAJA SELLER logo.")
