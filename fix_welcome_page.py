base_path = "templates/index.html.bak" if __import__("os").path.exists("templates/index.html.bak") else "templates/index.html"
with open(base_path, "r", encoding="utf-8") as f:
    src = f.read()

# ব্র্যান্ডিং ওয়েলকাম পেজের নামে আপডেট করা
src = (
    src.replace("RAJA PANEL STORE", "RAJA KEY STORE")
    .replace("Raja Panel Store", "RAJA KEY STORE")
    .replace("RAJA+PANEL+STORE", "RAJA+KEY+STORE")
)

if "<title>" in src and "</title>" in src:
    s = src.find("<title>") + len("<title>")
    e = src.find("</title>", s)
    src = src[:s] + "RAJA KEY STORE" + src[e:]

# ডানদিকে সরে যাওয়া বা সংকুচিত হওয়া রোধ এবং QR মডাল + raja2580@fam যুক্ত করা
clean_welcome_fix = '''
<style>
  html, body {
    width: 100% !important;
    max-width: 100vw !important;
    overflow-x: hidden !important;
    margin: 0 !important;
    padding: 0 !important;
    box-sizing: border-box !important;
  }
  *, *::before, *::after {
    box-sizing: border-box;
    max-width: 100%;
  }
  iframe {
    max-width: 100% !important;
  }
</style>
<script>
(function() {
  if (window.__rajaWelcomeFixed) return;
  window.__rajaWelcomeFixed = true;

  let isCreatingPayment = false;
  const origFetch = window.fetch;

  window.fetch = async function(input, init) {
    const url = typeof input === "string" ? input : (input && input.url) || "";
    const method = (init && init.method ? init.method : "GET").toUpperCase();

    if (url.includes("/api/payment/create") && method === "POST") {
      if (isCreatingPayment) {
        return new Response(JSON.stringify({ ok: false, error: "Request already in progress" }), {
          status: 429,
          headers: { "Content-Type": "application/json" }
        });
      }
      isCreatingPayment = true;
      setTimeout(() => { isCreatingPayment = false; }, 1200);
    }

    const res = await origFetch.apply(this, arguments);
    if (url.includes("/api/payment/create") && method === "POST" && res.ok) {
      try {
        const clone = res.clone();
        const data = await clone.json();
        setTimeout(() => openRajaQrModal(data), 120);
      } catch (e) {}
    }
    return res;
  };

  function openRajaQrModal(data) {
    const existing = document.getElementById("rajaFallbackQrModal");
    if (existing) existing.remove();

    const payload = (data && (data.data || data.order || data)) || {};
    const orderId = payload.order_id || payload.id || payload.tx_id || "ORDER-" + Date.now();
    const amount = payload.amount || document.querySelector('input[type="number"]')?.value || "1";

    let upiUri = payload.upi_uri || payload.qr_string || payload.payment_url ||
      `upi://pay?pa=raja2580@fam&pn=RAJA%20KEY%20STORE&am=${encodeURIComponent(amount)}&cu=INR&tn=${encodeURIComponent(orderId)}`;
    upiUri = upiUri.replace(/([?&]pa=)[^&]+/i, "$1raja2580@fam");

    const qrImgUrl = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(upiUri)}`;

    const overlay = document.createElement("div");
    overlay.id = "rajaFallbackQrModal";
    overlay.style.cssText = `
      position: fixed; inset: 0; z-index: 99999;
      background: rgba(5, 6, 15, 0.85);
      display: flex; align-items: center; justify-content: center;
      padding: 16px; box-sizing: border-box;
    `;

    overlay.innerHTML = `
      <div style="
        width: 100%; max-width: 360px; background: #131528;
        border: 1px solid rgba(139, 92, 246, 0.45); border-radius: 18px;
        padding: 20px; color: #fff; text-align: center; box-sizing: border-box;
      ">
        <div style="font-size: 16px; font-weight: 700; margin-bottom: 6px;">Instant UPI QR Payment — RAJA KEY STORE</div>
        <div style="font-size: 12px; color: #a5b4fc; margin-bottom: 14px;">Order: ${orderId} • Amount: ₹${amount}</div>
        <div style="background: #fff; padding: 10px; border-radius: 12px; display: inline-block; margin-bottom: 12px;">
          <img src="${qrImgUrl}" alt="UPI QR" style="width: 190px; height: 190px; display: block;" />
        </div>
        <div style="font-size: 11px; color: #cbd5e1; word-break: break-all; background: rgba(255,255,255,0.06); padding: 8px; border-radius: 8px; margin-bottom: 14px;">
          ${upiUri}
        </div>
        <button id="rajaCloseQrBtn" type="button" style="
          width: 100%; padding: 11px; border: 0; border-radius: 10px;
          background: linear-gradient(90deg, #7c3aed, #ec4899);
          color: #fff; font-weight: 700; cursor: pointer;
        ">Close QR Modal</button>
      </div>
    `;

    document.body.appendChild(overlay);
    document.getElementById("rajaCloseQrBtn").onclick = () => overlay.remove();
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) overlay.remove();
    });
  }
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", clean_welcome_fix + "\n</body>", 1)
else:
    src = src + "\n" + clean_welcome_fix

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Welcome page layout, branding, and QR modal fixed.")
