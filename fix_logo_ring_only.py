with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

fix_code = '''
<style>
  @keyframes rajaOnlyRingSpin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }

  .raja-logo-stage {
    position: relative !important;
    width: 112px !important;
    height: 112px !important;
    aspect-ratio: 1 / 1 !important;
    margin: 0 auto 12px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    overflow: visible !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-logo-stage .raja-outer-ring {
    position: absolute !important;
    inset: -6px !important;
    border-radius: 50% !important;
    border: 2.5px dashed rgba(251, 146, 60, 0.95) !important;
    box-shadow: 0 0 12px rgba(249, 115, 22, 0.6) !important;
    animation: rajaOnlyRingSpin 5s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-logo-stage .raja-static-circle {
    position: relative !important;
    width: 100% !important;
    height: 100% !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    z-index: 2 !important;
    animation: none !important;
    transform: none !important;
  }

  .raja-logo-stage .raja-static-circle img {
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
  function lockLogoRoundAndStatic() {
    const imgs = Array.from(document.querySelectorAll("img"));
    for (const img of imgs) {
      const s = img.getAttribute("src") || "";
      const alt = img.getAttribute("alt") || "";
      if (!s.includes("raja_logo") && !alt.toUpperCase().includes("RAJA")) continue;
      if (img.dataset.rajaLocked) continue;
      img.dataset.rajaLocked = "1";

      const oldParent = img.parentElement;
      const stage = document.createElement("div");
      stage.className = "raja-logo-stage";

      const ring = document.createElement("span");
      ring.className = "raja-outer-ring";

      const circleBox = document.createElement("div");
      circleBox.className = "raja-static-circle";
      circleBox.appendChild(img);

      stage.appendChild(ring);
      stage.appendChild(circleBox);

      if (oldParent && oldParent !== document.body) {
        // পুরনো ঘূর্ণায়মান কন্টেইনার বা ডুপ্লিকেট রিং পরিষ্কার করা
        Array.from(oldParent.querySelectorAll(".raja-ring-spinner")).forEach(n => n.remove());
        oldParent.style.animation = "none";
        oldParent.style.transform = "none";
        if (oldParent.children.length === 0) {
          oldParent.replaceWith(stage);
        } else {
          oldParent.prepend(stage);
        }
      } else {
        document.body.prepend(stage);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", lockLogoRoundAndStatic);
  } else {
    lockLogoRoundAndStatic();
  }
  setTimeout(lockLogoRoundAndStatic, 350);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", fix_code + "\n</body>", 1)
else:
    src = src + "\n" + fix_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Logo locked round & static with outer spinning ring only.")
