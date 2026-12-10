import os

target_html = "templates/index.html"
if not os.path.exists(target_html):
    raise FileNotFoundError("templates/index.html not found!")

with open(target_html, "r", encoding="utf-8") as f:
    src = f.read()

logo_url = "/static/raja_logo.jpg" if os.path.exists("static/raja_logo.jpg") else "/static/raja_logo.png"

updated = (
    src.replace("RAJA PANEL STORE", "RAJA KEY STORE")
    .replace("Raja Panel Store", "RAJA KEY STORE")
    .replace("PANEL SHOP", "")
    .replace(
        ">RP<",
        f'><img src="{logo_url}" alt="RAJA KEY STORE" style="width:100%;height:100%;object-fit:cover;border-radius:50%;display:block;" /><',
    )
)

style_and_replace = f'''
<style>
  .raja-circle-logo-img {{
    width: 100% !important;
    height: 100% !important;
    object-fit: cover !important;
    border-radius: 50% !important;
    display: block !important;
  }}
</style>
<script>
(function() {{
  function applyRajaLogo() {{
    const imgUrl = "{logo_url}";
    const candidates = Array.from(document.querySelectorAll("div, span, a, button"));
    for (const el of candidates) {{
      const txt = (el.innerText || "").trim();
      if ((txt === "RP" || txt === "RP\\nPANEL SHOP" || txt === "PANEL SHOP") && el.children.length <= 2) {{
        const box = el.closest('[class*="logo"], [class*="avatar"], [class*="circle"], [class*="badge"], [class*="icon"]') || el;
        if (box.dataset.rajaLogoApplied) continue;
        box.dataset.rajaLogoApplied = "1";
        box.style.overflow = "hidden";
        box.style.borderRadius = "50%";
        box.style.padding = "0";
        box.innerHTML = `<img src="${{imgUrl}}" alt="RAJA KEY STORE" class="raja-circle-logo-img" />`;
      }}
    }}
  }}
  if (document.readyState === "loading") {{
    document.addEventListener("DOMContentLoaded", applyRajaLogo);
  }} else {{
    applyRajaLogo();
  }}
  setTimeout(applyRajaLogo, 300);
}})();
</script>
'''

if "</body>" in updated:
    updated = updated.replace("</body>", style_and_replace + "\n</body>", 1)
else:
    updated = updated + "\n" + style_and_replace

with open(target_html, "w", encoding="utf-8") as f:
    f.write(updated)

print("Welcome logo updated using:", logo_url)
