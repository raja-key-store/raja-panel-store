import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# আগের সব রাজা লোগো ও রিংয়ের ইনজেক্টেড ব্লকগুলো পরিষ্কার করা
patterns = [
    r'<style>\s*@keyframes rajaSpinRing.*?</style>\s*<script>.*?</script>',
    r'<style>\s*@keyframes rajaOnlyRingSpin.*?</style>\s*<script>.*?</script>',
    r'<style>\s*@keyframes rajaSpinSideRing.*?</style>\s*<script>.*?</script>',
    r'<style>\s*@keyframes rajaOuterSpin.*?</style>\s*<script>.*?</script>',
    r'<style>\s*@keyframes rajaV1Orbit.*?</style>\s*<script>.*?</script>',
    r'<style>\s*\.raja-circle-logo-img.*?</style>\s*<script>.*?</script>',
]
for p in patterns:
    src = re.sub(p, "", src, flags=re.S)

perfect_ring_block = '''
<style>
  @keyframes rajaSmoothOrbit {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  .raja-perfect-stage {
    position: relative !important;
    width: 120px !important;
    height: 120px !important;
    min-width: 120px !important;
    min-height: 120px !important;
    max-width: 120px !important;
    max-height: 120px !important;
    margin: 12px auto 14px auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    border-radius: 50% !important;
    overflow: visible !important;
    background: transparent !important;
    transform: none !important;
    animation: none !important;
  }

  .raja-perfect-ring {
    position: absolute !important;
    top: -7px !important;
    left: -7px !important;
    width: calc(100% + 14px) !important;
    height: calc(100% + 14px) !important;
    border-radius: 50% !important;
    border: 3px dashed #ff7a3d !important;
    box-sizing: border-box !important;
    box-shadow: 0 0 12px rgba(255, 122, 61, 0.75) !important;
    transform-origin: 50% 50% !important;
    animation: rajaSmoothOrbit 4.5s linear infinite !important;
    pointer-events: none !important;
    z-index: 1 !important;
  }

  .raja-perfect-photo {
    position: relative !important;
    width: 108px !important;
    height: 108px !important;
    min-width: 108px !important;
    min-height: 108px !important;
    max-width: 108px !important;
    max-height: 108px !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    box-sizing: border-box !important;
    border: 2px solid rgba(255, 150, 80, 0.7) !important;
    background: #0b0916 !important;
    transform: none !important;
    animation: none !important;
    z-index: 2 !important;
  }

  .raja-perfect-photo img {
    width: 100% !important;
    height: 100% !important;
    border-radius: 50% !important;
    object-fit: cover !important;
    object-position: center !important;
    display: block !important;
    transform: none !important;
    animation: none !important;
  }
</style>
<script>
(function() {
  function buildCleanLogoRing() {
    const imgs = Array.from(document.querySelectorAll("img")).filter((img) => {
      const s = img.getAttribute("src") || "";
      const alt = img.getAttribute("alt") || "";
      return s.includes("raja_logo") || alt.toUpperCase().includes("RAJA");
    });

    if (!imgs.length) return;

    // একাধিক কপি তৈরি হয়ে থাকলে প্রথমটি রেখে বাকি ডুপ্লিকেট .raja-perfect-stage সরানো
    document.querySelectorAll(".raja-perfect-stage").forEach((el, idx) => {
      if (idx > 0) el.remove();
    });

    const img = imgs[0];
    if (img.closest(".raja-perfect-stage")) return;

    const host = img.closest('[class*="logo"], [class*="avatar"], [class*="circle"], [class*="badge"], [class*="icon"]') || img.parentElement;

    const stage = document.createElement("div");
    stage.className = "raja-perfect-stage";

    const ring = document.createElement("div");
    ring.className = "raja-perfect-ring";

    const photo = document.createElement("div");
    photo.className = "raja-perfect-photo";
    photo.appendChild(img);

    stage.appendChild(ring);
    stage.appendChild(photo);

    if (host && host !== document.body && host !== document.documentElement) {
      host.innerHTML = "";
      host.style.display = "flex";
      host.style.alignItems = "center";
      host.style.justifyContent = "center";
      host.style.overflow = "visible";
      host.style.background = "transparent";
      host.style.border = "none";
      host.style.boxShadow = "none";
      host.style.animation = "none";
      host.style.transform = "none";
      host.appendChild(stage);
    } else {
      document.body.prepend(stage);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", buildCleanLogoRing);
  } else {
    buildCleanLogoRing();
  }
  setTimeout(buildCleanLogoRing, 250);
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", perfect_ring_block + "\n</body>", 1)
else:
    src = src + "\n" + perfect_ring_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Cleaned old duplicate styles and applied smooth circular ring around static round logo.")
