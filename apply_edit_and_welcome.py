# --- 1. app.py-তে /api/admin/update_product রাউট ও reseller_price রিটার্ন নিশ্চিত করা ---
with open("app.py", "r", encoding="utf-8") as f:
    app_src = f.read()

start_upd = "# === ADMIN UPDATE PRODUCT BLOCK ==="
end_upd = "# === END ADMIN UPDATE PRODUCT BLOCK ==="
while start_upd in app_src and end_upd in app_src:
    s = app_src.find(start_upd)
    e = app_src.find(end_upd, s) + len(end_upd)
    app_src = app_src[:s] + app_src[e:]

update_route_block = f"""{start_upd}
@app.route("/api/admin/update_product", methods=["POST"])
def api_admin_update_product():
    user = get_current_user()
    if not user:
        return jsonify({{"status": "error", "message": "আগে সঠিকভাবে লগইন করুন।"}}), 401
    if not is_admin_session(user):
        return jsonify({{"status": "error", "message": "Admin access required"}}), 403
    data = request.json or {{}}
    prod_id = data.get("id")
    old_name = (data.get("old_product_name") or "").strip()
    old_plan = (data.get("old_plan") or "").strip()
    new_name = (data.get("product_name") or "").strip()
    new_plan = (data.get("plan") or "").strip()
    raw_price = data.get("price")
    raw_rp = data.get("reseller_price", "")

    if not new_name or not new_plan:
        return jsonify({{"status": "error", "message": "Product name and plan required"}}), 400
    try:
        price_val = round(float(raw_price), 2)
        if price_val < 0:
            return jsonify({{"status": "error", "message": "Invalid price"}}), 400
    except (TypeError, ValueError):
        return jsonify({{"status": "error", "message": "Enter valid regular price"}}), 400

    rp_val = None
    if raw_rp is not None and str(raw_rp).strip() != "":
        try:
            rp_val = max(0.0, round(float(raw_rp), 2))
        except (TypeError, ValueError):
            return jsonify({{"status": "error", "message": "Enter valid reseller price"}}), 400

    conn = get_db()
    _ensure_reseller_price_col(conn)
    if prod_id:
        conn.execute(
            "UPDATE products_catalog SET product_name = ?, plan = ?, price = ?, reseller_price = ? WHERE id = ?",
            (new_name, new_plan, price_val, rp_val, prod_id)
        )
    elif old_name and old_plan:
        conn.execute(
            "UPDATE products_catalog SET product_name = ?, plan = ?, price = ?, reseller_price = ? WHERE product_name = ? AND plan = ?",
            (new_name, new_plan, price_val, rp_val, old_name, old_plan)
        )
    else:
        conn.execute(
            "UPDATE products_catalog SET product_name = ?, plan = ?, price = ?, reseller_price = ? WHERE product_name = ? AND plan = ?",
            (new_name, new_plan, price_val, rp_val, new_name, new_plan)
        )
    conn.commit()
    conn.close()
    return jsonify({{"status": "success", "message": f"Updated {{new_name}} ({{new_plan}}) — ₹{{price_val:g}}"}})
{end_upd}
"""

if 'if __name__ == "__main__":' in app_src:
    app_src = app_src.replace('if __name__ == "__main__":', update_route_block + '\n\nif __name__ == "__main__":', 1)
else:
    app_src = app_src + "\n" + update_route_block

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app_src)

# --- 2. templates/index.html-এ Product Edit ও Welcome System যুক্ত করা ---
with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

ui_block = """
<!-- === WELCOME MODAL & EDIT PRODUCT MODAL === -->
<div id="raja-welcome-modal" class="hidden fixed inset-0 z-[95] bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
  <div class="w-full max-w-sm rounded-2xl bg-[#110e24] border border-purple-500/40 p-5 text-white shadow-2xl space-y-4">
    <div class="flex items-center justify-between">
      <span class="text-[11px] font-extrabold uppercase tracking-wider px-2.5 py-1 rounded-full bg-purple-500/20 text-purple-300 border border-purple-400/30">
        Welcome
      </span>
      <button type="button" onclick="closeWelcomeModal(true)" class="text-gray-400 hover:text-white text-sm">✕</button>
    </div>
    <div>
      <h3 id="raja-welcome-title" class="text-lg font-extrabold text-white">Welcome to RAJA PANEL STORE</h3>
      <p id="raja-welcome-sub" class="text-xs text-gray-300 mt-1.5 leading-relaxed">
        Instant key delivery, role-based pricing, and smooth order tracking. Ready to explore?
      </p>
    </div>
    <div class="flex gap-2 pt-1">
      <button type="button" onclick="closeWelcomeModal(false)" class="flex-1 py-2.5 rounded-xl btn-gradient text-white font-extrabold text-xs">
        Enter Store
      </button>
      <button type="button" onclick="closeWelcomeModal(true)" class="px-3.5 py-2.5 rounded-xl bg-white/5 border border-white/10 text-gray-300 font-bold text-xs">
        Don't show again
      </button>
    </div>
  </div>
</div>

<div id="raja-edit-prod-modal" class="hidden fixed inset-0 z-[96] bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
  <div class="w-full max-w-sm rounded-2xl bg-[#110e24] border border-cyan-500/40 p-5 text-white shadow-2xl space-y-3">
    <div class="flex items-center justify-between">
      <h3 class="text-sm font-extrabold text-cyan-300"><i class="fa-solid fa-pen-to-square mr-1"></i> Edit Product Plan</h3>
      <button type="button" onclick="closeEditProductModal()" class="text-gray-400 hover:text-white text-sm">✕</button>
    </div>
    <input type="hidden" id="edit-prod-id" />
    <input type="hidden" id="edit-prod-old-name" />
    <input type="hidden" id="edit-prod-old-plan" />
    <div>
      <label class="text-[11px] text-gray-300 block mb-1">Product Name</label>
      <input type="text" id="edit-prod-name" class="w-full bg-[#090814] border border-purple-500/30 rounded-xl px-3 py-2 text-xs text-white" />
    </div>
    <div class="grid grid-cols-2 gap-2">
      <div>
        <label class="text-[11px] text-gray-300 block mb-1">Plan</label>
        <input type="text" id="edit-prod-plan" class="w-full bg-[#090814] border border-purple-500/30 rounded-xl px-3 py-2 text-xs text-white" />
      </div>
      <div>
        <label class="text-[11px] text-gray-300 block mb-1">User Price (₹)</label>
        <input type="number" step="0.01" id="edit-prod-price" class="w-full bg-[#090814] border border-purple-500/30 rounded-xl px-3 py-2 text-xs text-white" />
      </div>
    </div>
    <div>
      <label class="text-[11px] text-amber-300 block mb-1">Custom Reseller Price (₹) — optional</label>
      <input type="number" step="0.01" id="edit-prod-reseller-price" placeholder="Leave empty to use User Price" class="w-full bg-[#090814] border border-amber-500/30 rounded-xl px-3 py-2 text-xs text-white" />
    </div>
    <div class="flex gap-2 pt-2">
      <button type="button" onclick="saveEditedProductPlan()" class="flex-1 py-2.5 rounded-xl btn-gradient text-white font-extrabold text-xs">
        Save Changes
      </button>
      <button type="button" onclick="closeEditProductModal()" class="px-4 py-2.5 rounded-xl bg-white/5 border border-white/10 text-gray-300 font-bold text-xs">
        Cancel
      </button>
    </div>
  </div>
</div>

<script>
(function() {
  function attachEditButtonsToCatalog() {
    const list = document.getElementById("adm-catalog-list");
    if (!list) return;
    const rows = list.children;
    const catalog = (window.appState && Array.isArray(window.appState.catalog)) ? window.appState.catalog : [];
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if (!row || row.dataset.editEnhanced === "1") continue;
      const item = catalog[i] || {};
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-300 text-[11px] font-bold shrink-0";
      btn.innerHTML = '<i class="fa-solid fa-pen"></i> Edit';
      btn.onclick = function() {
        openEditProductModal(item, row.innerText || "");
      };
      const delBtn = row.querySelector("button");
      if (delBtn && delBtn.parentElement) {
        const wrap = document.createElement("div");
        wrap.className = "flex items-center gap-1.5 shrink-0";
        delBtn.parentElement.insertBefore(wrap, delBtn);
        wrap.appendChild(btn);
        wrap.appendChild(delBtn);
      } else {
        row.appendChild(btn);
      }
      row.dataset.editEnhanced = "1";
    }
  }

  window.openEditProductModal = function(item, fallbackText) {
    let pName = item.product_name || "";
    let pPlan = item.plan || "";
    let pPrice = item.price !== undefined ? item.price : "";
    let pRes = (item.reseller_price !== undefined && item.reseller_price !== null) ? item.reseller_price : "";

    if (!pName && fallbackText) {
      const parts = fallbackText.split("•").map(s => s.trim());
      if (parts[0]) pName = parts[0];
      if (parts[1]) pPlan = parts[1];
      if (parts[2]) {
        const m = parts[2].match(/([0-9]+(?:\\.[0-9]+)?)/);
        if (m) pPrice = m[1];
      }
    }

    document.getElementById("edit-prod-id").value = item.id || "";
    document.getElementById("edit-prod-old-name").value = pName;
    document.getElementById("edit-prod-old-plan").value = pPlan;
    document.getElementById("edit-prod-name").value = pName;
    document.getElementById("edit-prod-plan").value = pPlan;
    document.getElementById("edit-prod-price").value = pPrice;
    document.getElementById("edit-prod-reseller-price").value = pRes;
    document.getElementById("raja-edit-prod-modal").classList.remove("hidden");
  };

  window.closeEditProductModal = function() {
    document.getElementById("raja-edit-prod-modal").classList.add("hidden");
  };

  window.saveEditedProductPlan = async function() {
    const payload = {
      id: document.getElementById("edit-prod-id").value || null,
      old_product_name: document.getElementById("edit-prod-old-name").value,
      old_plan: document.getElementById("edit-prod-old-plan").value,
      product_name: document.getElementById("edit-prod-name").value.trim(),
      plan: document.getElementById("edit-prod-plan").value.trim(),
      price: document.getElementById("edit-prod-price").value,
      reseller_price: document.getElementById("edit-prod-reseller-price").value
    };
    try {
      const res = await fetch("/api/admin/update_product", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.status === "success") {
        window.closeEditProductModal();
        if (typeof loadState === "function") await loadState();
        if (typeof showToast === "function") showToast(data.message || "Updated");
      } else {
        alert(data.message || "Update failed");
      }
    } catch (e) {
      alert("Network error while updating product");
    }
  };

  window.closeWelcomeModal = function(permanent) {
    if (permanent) {
      localStorage.setItem("raja_welcome_dismissed_v1", "1");
    } else {
      sessionStorage.setItem("raja_welcome_shown_session", "1");
    }
    document.getElementById("raja-welcome-modal").classList.add("hidden");
  };

  function maybeShowWelcome() {
    if (localStorage.getItem("raja_welcome_dismissed_v1") === "1") return;
    if (sessionStorage.getItem("raja_welcome_shown_session") === "1") return;
    const u = (window.appState && window.appState.user) ? window.appState.user : null;
    if (u && u.username) {
      document.getElementById("raja-welcome-title").textContent = "Welcome, " + u.username + "!";
      document.getElementById("raja-welcome-sub").textContent =
        "Role: " + (u.role || "User") + " • Wallet: ₹" + Number(u.balance || 0).toFixed(2) + ". Browse plans and get instant keys.";
    }
    document.getElementById("raja-welcome-modal").classList.remove("hidden");
  }

  const obs = new MutationObserver(() => attachEditButtonsToCatalog());
  document.addEventListener("DOMContentLoaded", () => {
    const catList = document.getElementById("adm-catalog-list");
    if (catList) obs.observe(catList, { childList: true, subtree: true });
    attachEditButtonsToCatalog();
    setTimeout(maybeShowWelcome, 450);
  });
})();
</script>
"""

if "raja-edit-prod-modal" not in html:
    if "</body>" in html:
        html = html.replace("</body>", ui_block + "\n</body>", 1)
    else:
        html = html + ui_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Product Edit & Welcome System applied.")
