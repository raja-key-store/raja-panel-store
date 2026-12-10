with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

hook_code = """
<script id="rajaStartQrOverride">
(function() {
  function hookResellerQr() {
    window.startQrDeposit = function(amt) {
      window.__rajaPendingResellerUpgrade = true;
      if (typeof window.openRajaScanPay === "function") {
        window.openRajaScanPay(amt || "1");
      }
    };
    const upgBtn = document.getElementById("upgrade-btn");
    if (upgBtn) {
      upgBtn.removeAttribute("onclick");
      upgBtn.addEventListener("click", function(e) {
        e.preventDefault();
        e.stopPropagation();
        if (typeof e.stopImmediatePropagation === "function") e.stopImmediatePropagation();
        window.startQrDeposit("1");
      }, true);
    }
  }
  hookResellerQr();
  document.addEventListener("DOMContentLoaded", hookResellerQr);
  setTimeout(hookResellerQr, 300);
})();
</script>
"""

if "</body>" in src and "rajaStartQrOverride" not in src:
    src = src.replace("</body>", hook_code + "\n</body>", 1)
elif "rajaStartQrOverride" not in src:
    src = src + "\n" + hook_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Overrode startQrDeposit and upgrade-btn to open new Scan & Pay modal.")
