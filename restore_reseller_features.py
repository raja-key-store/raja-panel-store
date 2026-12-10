import re

with open("app.py", "r", encoding="utf-8") as f:
    app_code = f.read()

# 1. products_catalog টেবিলে reseller_price কলাম নিশ্চিত করা (না থাকলে যুক্ত হবে)
if "reseller_price" not in app_code:
    migration_snippet = """
        try:
            cols = [r[1] for r in cur.execute("PRAGMA table_info(products_catalog)").fetchall()]
            if "reseller_price" not in cols:
                cur.execute("ALTER TABLE products_catalog ADD COLUMN reseller_price REAL")
                conn.commit()
        except Exception:
            pass
"""
    if "def init_db(" in app_code:
        app_code = re.sub(
            r'(def init_db\([^\)]*\):.*?)(\n\n|\ndef )',
            lambda m: m.group(1) + migration_snippet + m.group(2),
            app_code,
            count=1,
            flags=re.DOTALL
        )

# 2. resolve_price_for_user ফাংশন যুক্ত/আপডেট করা: Reseller হলে কাস্টম reseller_price (না থাকলে regular price), User হলে regular price
resolver_code = """
def resolve_price_for_user(regular_price, reseller_price=None, role="User"):
    reg = float(regular_price or 0)
    if str(role or "User").strip().lower() == "reseller" and reseller_price is not None and str(reseller_price).strip() != "":
        try:
            rp = float(reseller_price)
            if rp > 0:
                return round(rp, 2)
        except Exception:
            pass
    return round(reg, 2)
"""
if "def resolve_price_for_user(" not in app_code:
    anchor = "if __name__"
    if anchor in app_code:
        app_code = app_code.replace(anchor, resolver_code + "\n" + anchor, 1)
    else:
        app_code += "\n" + resolver_code

# 3. অ্যাডমিনের জন্য কাস্টম Reseller Price আপডেট করার API endpoint যুক্ত করা
reseller_api_code = """
@app.route("/api/admin/set-reseller-price", methods=["POST"])
def api_admin_set_reseller_price():
    u = current_user()
    if not u or str(u.get("role", "")).lower() != "admin":
        return jsonify({"ok": False, "error": "Admin access required"}), 403
    data = request.get_json(silent=True) or {}
    product_id = data.get("id") or data.get("product_id")
    raw_rp = data.get("reseller_price", None)
    if not product_id:
        return jsonify({"ok": False, "error": "Product ID required"}), 400
    rp_val = None
    if raw_rp is not None and str(raw_rp).strip() != "":
        try:
            rp_val = round(float(raw_rp), 2)
            if rp_val < 0:
                return jsonify({"ok": False, "error": "Invalid price"}), 400
        except Exception:
            return jsonify({"ok": False, "error": "Invalid number"}), 400
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("UPDATE products_catalog SET reseller_price = ? WHERE id = ?", (rp_val, int(product_id)))
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "id": int(product_id), "reseller_price": rp_val})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
"""
if "/api/admin/set-reseller-price" not in app_code:
    anchor = "if __name__"
    if anchor in app_code:
        app_code = app_code.replace(anchor, reseller_api_code + "\n" + anchor, 1)
    else:
        app_code += "\n" + reseller_api_code

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 4. Admin প্যানেলে Add Store Product Plan সেকশনের নিচে Reseller Price Edit বক্স যুক্ত করা (বর্তমান UI অপরিবর্তিত রেখে)
reseller_ui_block = """
<div id="resellerPriceEditorBox" class="mt-4 p-3.5 rounded-xl bg-[#0b1224] border border-amber-400/30">
  <div class="text-xs font-extrabold text-amber-300 mb-2 flex items-center gap-1.5">
    <i class="fa-solid fa-tags"></i> Reseller Custom Price Manager
  </div>
  <p class="text-[11px] text-gray-400 mb-2.5">Reseller role users pay this custom price; regular Users pay catalog price.</p>
  <div id="resellerPricePlanList" class="space-y-2"></div>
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
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-white truncate">${p.name || 'Product'} • ${p.plan || ''}</span>
            <span class="text-cyan-300 font-semibold shrink-0 ml-2">Reg: ₹${regP}</span>
          </div>
          <div class="flex items-center gap-2">
            <input id="${inpId}" type="number" step="0.01" value="${resP}" placeholder="Reseller ₹ (blank = regular)"
              class="flex-1 px-2.5 py-1.5 rounded-lg bg-[#111930] border border-white/15 text-xs text-white" />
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

print("Restored reseller custom pricing backend & UI cleanly.")
