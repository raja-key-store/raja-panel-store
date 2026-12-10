with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

target_str = 'if (btn.closest("#rajaFgModal")) return;'
replacement_str = '''if (btn.closest("#rajaFgModal")) return;
    const fullText = ((btn.innerText || "") + " " + (btn.getAttribute("onclick") || "")).toLowerCase();
    if (fullText.includes("auto-upgrade") || fullText.includes("become a reseller") || fullText.includes("upgrade")) {
      e.preventDefault();
      e.stopPropagation();
      if (typeof e.stopImmediatePropagation === "function") e.stopImmediatePropagation();
      window.__rajaPendingResellerUpgrade = true;
      window.openRajaScanPay("1");
      return;
    }'''

if target_str in src and "window.__rajaPendingResellerUpgrade = true;" not in src:
    src = src.replace(target_str, replacement_str, 1)

old_hide_fn = '''  function hideOtherModals() {
    document.querySelectorAll("div, section, dialog, aside").forEach(function(el) {
      if (el.id === "rajaFgModal" || el.closest("#rajaFgModal")) return;
      const t = el.innerText || "";
      if (t.includes("Close QR Modal") || t.includes("Instant UPI QR Payment")) {
        const box = el.closest("[class*='modal' i], [class*='popup' i], [class*='backdrop' i], [class*='overlay' i]") || el;
        if (box && box.id !== "rajaFgModal" && box.tagName !== "BODY") {
          box.style.setProperty("display", "none", "important");
        }
      }
    });
  }'''

new_hide_fn = '''  function hideOtherModals() {
    document.querySelectorAll("div, section, dialog, aside").forEach(function(el) {
      if (el.id === "rajaFgModal" || el.closest("#rajaFgModal")) return;
      const t = el.innerText || "";
      if (t.includes("Close QR Modal") || t.includes("Instant UPI QR Payment")) {
        let cur = el;
        while (cur && cur !== document.body && cur.parentElement !== document.body) {
          cur = cur.parentElement;
        }
        if (cur && cur.id !== "rajaFgModal" && cur !== document.body) {
          cur.style.setProperty("display", "none", "important");
        }
        el.style.setProperty("display", "none", "important");
      }
    });
  }'''

if old_hide_fn in src:
    src = src.replace(old_hide_fn, new_hide_fn, 1)

old_poll_call = 'const r = await fetch("/api/raja/check-deposit?order_id=" + encodeURIComponent(oid), { cache: "no-store" });'
new_poll_call = 'const r = await fetch("/api/raja/check-deposit?order_id=" + encodeURIComponent(oid) + (window.__rajaPendingResellerUpgrade ? "&upgrade_reseller=1" : ""), { cache: "no-store" });'
if old_poll_call in src:
    src = src.replace(old_poll_call, new_poll_call, 1)

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Reseller button now redirects directly to new FamGateway Scan & Pay modal.")
