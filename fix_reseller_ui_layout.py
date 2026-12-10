with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# পুরো পেজ ও body-তে overflow-x-hidden নিশ্চিত করা যাতে ডানদিকে সরে না যায়
if "overflow-x: hidden" not in html and "overflow-x-hidden" not in html:
    html = html.replace("<body", '<body class="overflow-x-hidden"', 1)

style_fix = """
<style id="fix-layout-overflow">
  html, body { max-width: 100vw; overflow-x: hidden !important; }
  #resellerPriceEditorBox { max-width: 100%; width: 100%; box-sizing: border-box; overflow-x: hidden; }
</style>
"""
if "fix-layout-overflow" not in html:
    if "</head>" in html:
        html = html.replace("</head>", style_fix + "\n</head>", 1)
    else:
        html = style_fix + html

# resllerPriceEditorBox কে একটি সীমিত প্রস্থের কন্টেইনারের ভেতরে রাখা
reseller_ui_block = """
<div class="max-w-3xl mx-auto px-3 pb-24 w-full box-border overflow-x-hidden">
  <div id="resellerPriceEditorBox" class="mt-4 p-3.5 rounded-xl bg-[#0b1224] border border-amber-400/30">
    <div class="text-xs font-extrabold text-amber-300 mb-2 flex items-center gap-1.5">
      <i class="fa-solid fa-tags"></i> Reseller Custom Price Manager
    </div>
    <p class="text-[11px] text-gray-400 mb-2.5">Reseller role users pay this custom price; regular Users pay catalog price.</p>
    <div id="resellerPricePlanList" class="space-y-2"></div>
  </div>
</div>

<script>
async function saveResellerPlanPrice(productId, inputId) {
  const inp = document.getElementById(inputId);
  if (!inp) return;
  const val = inp.value.trim();
  const res = await fetch('/api/admin/set-reseller-price', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: productId, reseller_price: val === '' ? null : parseFloat(val) })
  });
  const data = await res.json().catch(() => ({}));
  if (res.ok && data.ok) {
    alert('Reseller price updated!');
    if (typeof loadStore === 'function') loadStore();
    if (typeof loadAdminCatalog === 'function') loadAdminCatalog();
    renderResellerPriceEditor();
  } else {
    alert(data.error || 'Failed to update reseller price');
  }
}

async function renderResellerPriceEditor() {
  const box = document.getElementById('resellerPricePlanList');
  if (!box) return;
  try {
    const res = await fetch('/api/store');
    const data = await res.json().catch(() => ({}));
    const items = data.products || data.catalog || [];
    if (!Array.isArray(items) || items.length === 0) {
      box.innerHTML = '<div class="text-xs text-gray-500">No catalog plans found.</div>';
      return;
    }
    box.innerHTML = items.map((p, i) => {
      const pid = p.id || p.product_id;
      const inpId = 'rp_inp_' + (pid || i);
      const regP = p.price ?? p.regular_price ?? 0;
      const resP = p.reseller_price ?? '';
      return `
        <div class="p-2.5 rounded-lg bg-[#090e1a] border border-white/10 flex flex-col gap-2">
          <div class="flex items-center justify-between text-xs gap-2">
            <span class="font-bold text-white truncate">${p.name || 'Product'} • ${p.plan || ''}</span>
            <span class="text-cyan-300 font-semibold shrink-0">Reg: ₹${regP}</span>
          </div>
          <div class="flex items-center gap-2">
            <input id="${inpId}" type="number" step="0.01" value="${resP}" placeholder="Reseller ₹ (blank = regular)"
              class="flex-1 min-w-0 px-2.5 py-1.5 rounded-lg bg-[#111930] border border-white/15 text-xs text-white" />
            <button type="button" onclick="saveResellerPlanPrice(${pid}, '${inpId}')"
              class="px-3 py-1.5 rounded-lg bg-amber-500/20 border border-amber-400/50 text-amber-300 text-xs font-bold shrink-0">
              Save
            </button>
          </div>
        </div>
      `;
    }).join('');
  } catch (e) {}
}

document.addEventListener('DOMContentLoaded', () => {
  setTimeout(renderResellerPriceEditor, 600);
});
</script>
"""

if "resellerPriceEditorBox" not in html:
    if "</body>" in html:
        html = html.replace("</body>", reseller_ui_block + "\n</body>", 1)
    else:
        html += "\n" + reseller_ui_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Fixed UI overflow and aligned Reseller Custom Price Manager.")
