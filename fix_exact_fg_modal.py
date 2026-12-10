with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো সব rajaScanPayStyle, rajaScanPayModal, rajaScanPayScript ব্লকগুলো মুছে ফেলা
while '<style id="rajaScanPayStyle">' in src and '</style>' in src:
    s = src.find('<style id="rajaScanPayStyle">')
    e = src.find('</style>', s) + len('</style>')
    src = src[:s] + src[e:]

while '<div id="rajaScanPayModal"' in src and '<script id="rajaScanPayScript">' in src:
    s = src.find('<div id="rajaScanPayModal"')
    e = src.find('</script>', s) + len('</script>')
    src = src[:s] + src[e:]

exact_fg_block = '''
<style id="rajaScanPayStyle">
  #rajaFgModal.raja-fg-backdrop {
    position: fixed !important;
    inset: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    background: rgba(7, 6, 18, 0.92) !important;
    backdrop-filter: blur(6px) !important;
    z-index: 2147483647 !important;
    display: none !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 14px !important;
    overflow-y: auto !important;
    box-sizing: border-box !important;
  }
  #rajaFgModal.raja-fg-backdrop.open {
    display: flex !important;
  }
  #rajaFgModal .raja-fg-card {
    width: 100% !important;
    max-width: 390px !important;
    background: #141129 !important;
    border: 1px solid rgba(139, 92, 246, 0.35) !important;
    border-radius: 22px !important;
    padding: 16px !important;
    color: #ffffff !important;
    box-shadow: 0 20px 45px rgba(0, 0, 0, 0.85) !important;
    font-family: inherit !important;
    box-sizing: border-box !important;
    position: relative !important;
  }
  #rajaFgModal .raja-fg-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 4px;
  }
  #rajaFgModal .raja-fg-close {
    width: 32px;
    height: 32px;
    border-radius: 9px;
    border: 1px solid rgba(255,255,255,0.14);
    background: rgba(255,255,255,0.06);
    color: #fff;
    font-size: 15px;
    cursor: pointer;
    line-height: 1;
  }
  #rajaFgModal .raja-fg-title {
    font-size: 18px;
    font-weight: 700;
    margin: 0;
  }
  #rajaFgModal .raja-fg-amt {
    font-size: 26px;
    font-weight: 800;
    color: #22c55e;
    margin: 2px 0 2px;
    line-height: 1.15;
  }
  #rajaFgModal .raja-fg-sub {
    font-size: 12px;
    color: #94a3b8;
    margin-bottom: 10px;
  }
  #rajaFgModal .raja-fg-qr-row {
    display: flex;
    gap: 12px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
    padding: 10px;
    align-items: center;
    margin-bottom: 10px;
  }
  #rajaFgModal .raja-fg-qr-box {
    width: 124px;
    height: 124px;
    min-width: 124px;
    min-height: 124px;
    background: #ffffff;
    border-radius: 10px;
    padding: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-sizing: border-box;
  }
  #rajaFgModal .raja-fg-qr-box img {
    width: 100% !important;
    height: 100% !important;
    object-fit: contain;
    display: block;
  }
  #rajaFgModal .raja-fg-steps {
    display: flex;
    flex-direction: column;
    gap: 8px;
    flex: 1;
  }
  #rajaFgModal .raja-fg-step {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    font-size: 11.5px;
    line-height: 1.28;
  }
  #rajaFgModal .raja-fg-num {
    min-width: 18px;
    height: 18px;
    border-radius: 999px;
    background: rgba(99, 102, 241, 0.25);
    border: 1px solid rgba(129, 140, 248, 0.5);
    color: #c7d2fe;
    font-size: 10.5px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  #rajaFgModal .raja-fg-meta {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 8px 11px;
    font-size: 12px;
    margin-bottom: 10px;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  #rajaFgModal .raja-fg-timer {
    background: rgba(245, 158, 11, 0.12);
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-radius: 12px;
    padding: 8px;
    text-align: center;
    margin-bottom: 10px;
  }
  #rajaFgModal .raja-fg-timer-lbl {
    font-size: 10.5px;
    letter-spacing: 0.5px;
    color: #fbbf24;
    font-weight: 700;
  }
  #rajaFgModal .raja-fg-timer-val {
    font-size: 22px;
    font-weight: 800;
    color: #fde68a;
    margin-top: 1px;
    font-variant-numeric: tabular-nums;
  }
  #rajaFgModal .raja-fg-wait {
    background: rgba(234, 179, 8, 0.14);
    border: 1px solid rgba(234, 179, 8, 0.35);
    color: #facc15;
    border-radius: 10px;
    padding: 8px 10px;
    text-align: center;
    font-size: 12.5px;
    font-weight: 600;
    margin-bottom: 6px;
  }
  #rajaFgModal .raja-fg-note {
    font-size: 11px;
    color: #94a3b8;
    text-align: center;
    margin-bottom: 10px;
  }
  #rajaFgModal .raja-fg-actions {
    display: flex;
    flex-direction: column;
    gap: 7px;
  }
  #rajaFgModal .raja-fg-upi-btn {
    width: 100%;
    padding: 9px 12px;
    border-radius: 10px;
    border: none;
    background: linear-gradient(90deg, #6366f1, #8b5cf6);
    color: #fff;
    font-weight: 700;
    font-size: 12.5px;
    cursor: pointer;
    text-decoration: none;
    text-align: center;
    display: block;
    box-sizing: border-box;
  }
  #rajaFgModal .raja-fg-cancel-btn {
    width: 100%;
    padding: 9px 12px;
    border-radius: 10px;
    border: 1px solid rgba(248, 113, 113, 0.35);
    background: rgba(239, 68, 68, 0.12);
    color: #fca5a5;
    font-weight: 600;
    font-size: 12.5px;
    cursor: pointer;
  }

  #rajaFgExpired.raja-fg-exp {
    display: none;
    text-align: center;
    padding: 18px 8px 10px;
  }
  #rajaFgExpired.raja-fg-exp.show {
    display: block;
  }
  #rajaFgExpired .raja-fg-exp-icon {
    width: 60px;
    height: 60px;
    margin: 0 auto 14px;
    border-radius: 999px;
    background: rgba(244, 63, 94, 0.14);
    border: 1px solid rgba(244, 63, 94, 0.35);
    color: #fb7185;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 28px;
    font-weight: 700;
  }
  #rajaFgExpired .raja-fg-exp-title {
    font-size: 22px;
    font-weight: 800;
    color: #ffffff;
    margin: 0 0 10px;
  }
  #rajaFgExpired .raja-fg-exp-desc {
    font-size: 13px;
    line-height: 1.5;
    color: #cbd5e1;
    margin: 0 auto 14px;
    max-width: 310px;
  }
  #rajaFgExpired .raja-fg-exp-order {
    font-size: 12.5px;
    color: #94a3b8;
    margin-bottom: 18px;
  }
  #rajaFgExpired .raja-fg-exp-regen {
    width: 100%;
    padding: 12px 14px;
    border-radius: 12px;
    border: none;
    background: linear-gradient(90deg, #ef4444, #fb7185);
    color: #ffffff;
    font-weight: 700;
    font-size: 14px;
    cursor: pointer;
    margin-bottom: 10px;
  }
  #rajaFgExpired .raja-fg-exp-close {
    width: 100%;
    padding: 11px 14px;
    border-radius: 12px;
    border: 1px solid rgba(148, 163, 184, 0.25);
    background: rgba(255, 255, 255, 0.04);
    color: #e2e8f0;
    font-weight: 600;
    font-size: 13.5px;
    cursor: pointer;
  }
</style>

<div id="rajaFgModal" class="raja-fg-backdrop" role="dialog" aria-modal="true">
  <div class="raja-fg-card">
    <div id="rajaFgActive">
      <div class="raja-fg-top">
        <h3 class="raja-fg-title">Scan &amp; Pay</h3>
        <button type="button" class="raja-fg-close" id="rajaFgCloseTop">✕</button>
      </div>

      <div class="raja-fg-amt" id="rajaFgAmount">₹1.00</div>
      <div class="raja-fg-sub">Scan this QR with any UPI app and pay • RAJA KEY STORE</div>

      <div class="raja-fg-qr-row">
        <div class="raja-fg-qr-box" id="rajaFgQrBox"></div>
        <div class="raja-fg-steps">
          <div class="raja-fg-step">
            <span class="raja-fg-num">1</span>
            <div><strong>Open UPI app</strong><br><span style="color:#cbd5e1;">PhonePe, GPay, Paytm, FamApp</span></div>
          </div>
          <div class="raja-fg-step">
            <span class="raja-fg-num">2</span>
            <div><strong>Scan &amp; pay</strong><br><span style="color:#cbd5e1;">Exact <span id="rajaFgExact">₹1.00</span></span></div>
          </div>
          <div class="raja-fg-step">
            <span class="raja-fg-num">3</span>
            <div><strong>Auto credit</strong><br><span style="color:#cbd5e1;">Balance added to RAJA KEY STORE</span></div>
          </div>
        </div>
      </div>

      <div class="raja-fg-meta">
        <div>Pay to <strong id="rajaFgUpiId">raja2580@fam</strong></div>
        <div>Order <span id="rajaFgOrderId" style="color:#cbd5e1;font-weight:600;">Creating...</span></div>
      </div>

      <div class="raja-fg-timer">
        <div class="raja-fg-timer-lbl">QR EXPIRES IN</div>
        <div class="raja-fg-timer-val" id="rajaFgTimer">5:00</div>
      </div>

      <div class="raja-fg-wait" id="rajaFgStatus">● Waiting for payment...</div>
      <div class="raja-fg-note">Do not close this page until the payment is confirmed. Balance is added automatically.</div>

      <div class="raja-fg-actions">
        <a id="rajaFgUpiLink" class="raja-fg-upi-btn" href="#">Open UPI App (<span id="rajaFgBtnUpi">raja2580@fam</span>)</a>
        <button type="button" class="raja-fg-cancel-btn" id="rajaFgCancel">Cancel this deposit</button>
      </div>
    </div>

    <div id="rajaFgExpired" class="raja-fg-exp">
      <div class="raja-fg-exp-icon">◷</div>
      <h3 class="raja-fg-exp-title">Payment expired</h3>
      <p class="raja-fg-exp-desc">
        The time window for this QR has ended. Do not pay on it. Generate a new QR to continue.
      </p>
      <div class="raja-fg-exp-order" id="rajaFgExpOrder">Order -</div>
      <button type="button" class="raja-fg-exp-regen" id="rajaFgRegen">Generate new QR</button>
      <button type="button" class="raja-fg-exp-close" id="rajaFgExpClose">Close</button>
    </div>
  </div>
</div>

<script id="rajaFgScript">
(function() {
  const DURATION_SEC = 300;
  let cdTimer = null;
  let pollTimer = null;
  let leftSec = DURATION_SEC;
  let lastAmount = "1";
  let activeOrderId = "";

  function hideOtherModals() {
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
  }

  function stopAll() {
    clearInterval(cdTimer);
    clearInterval(pollTimer);
  }

  function showExpired() {
    stopAll();
    const act = document.getElementById("rajaFgActive");
    const exp = document.getElementById("rajaFgExpired");
    const eo = document.getElementById("rajaFgExpOrder");
    if (eo) eo.textContent = "Order " + (activeOrderId || "-");
    if (act) act.style.setProperty("display", "none", "important");
    if (exp) {
      exp.classList.add("show");
      exp.style.setProperty("display", "block", "important");
    }
  }

  function showActive() {
    const act = document.getElementById("rajaFgActive");
    const exp = document.getElementById("rajaFgExpired");
    if (exp) {
      exp.classList.remove("show");
      exp.style.setProperty("display", "none", "important");
    }
    if (act) act.style.setProperty("display", "block", "important");
  }

  function startCd() {
    clearInterval(cdTimer);
    leftSec = DURATION_SEC;
    const el = document.getElementById("rajaFgTimer");
    function step() {
      if (leftSec <= 0) {
        showExpired();
        return;
      }
      const m = Math.floor(leftSec / 60);
      const s = leftSec % 60;
      if (el) el.textContent = m + ":" + String(s).padStart(2, "0");
      leftSec -= 1;
    }
    step();
    cdTimer = setInterval(step, 1000);
  }

  function startPoll(oid) {
    clearInterval(pollTimer);
    pollTimer = setInterval(async function() {
      if (!oid) return;
      try {
        const r = await fetch("/api/raja/check-deposit?order_id=" + encodeURIComponent(oid), { cache: "no-store" });
        const d = await r.json();
        if (d && d.status === "paid") {
          stopAll();
          const st = document.getElementById("rajaFgStatus");
          if (st) st.textContent = "✔ Payment confirmed! Crediting balance...";
          setTimeout(function() { window.location.reload(); }, 900);
        } else if (d && d.status === "expired") {
          showExpired();
        }
      } catch (_) {}
    }, 3000);
  }

  function pickAmount() {
    const inputs = document.querySelectorAll("input[type='number'], input[name*='amount' i], input[id*='amount' i], input[placeholder*='amount' i], input[placeholder*='₹']");
    for (const inp of inputs) {
      const v = (inp.value || "").trim();
      if (v && !isNaN(parseFloat(v)) && parseFloat(v) > 0) return v;
    }
    return "1";
  }

  window.triggerRajaQrExpired = showExpired;

  window.openRajaScanPay = async function(rawAmt) {
    hideOtherModals();
    showActive();
    stopAll();

    lastAmount = rawAmt || pickAmount();
    const numVal = parseFloat(String(lastAmount).replace(/[^0-9.]/g, ""));
    const amtNum = (!isNaN(numVal) && numVal > 0) ? numVal.toFixed(2) : "1.00";
    const amtText = "₹" + amtNum;

    const modal = document.getElementById("rajaFgModal");
    const amtEl = document.getElementById("rajaFgAmount");
    const exEl = document.getElementById("rajaFgExact");
    const ordEl = document.getElementById("rajaFgOrderId");
    const upiEl = document.getElementById("rajaFgUpiId");
    const btnUpiEl = document.getElementById("rajaFgBtnUpi");
    const linkEl = document.getElementById("rajaFgUpiLink");
    const stEl = document.getElementById("rajaFgStatus");
    const qrBox = document.getElementById("rajaFgQrBox");

    if (amtEl) amtEl.textContent = amtText;
    if (exEl) exEl.textContent = amtText;
    if (ordEl) ordEl.textContent = "Creating...";
    if (stEl) stEl.textContent = "● Creating order scanner...";
    if (qrBox) qrBox.innerHTML = "";
    if (modal) modal.classList.add("open");

    try {
      const res = await fetch("/api/raja/create-deposit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ amount: parseFloat(amtNum) })
      });
      const gw = await res.json();
      if (!gw || !gw.ok) {
        if (stEl) stEl.textContent = "⚠ " + ((gw && gw.error) || "Failed to create order");
        return;
      }

      activeOrderId = String(gw.order_id || "");
      const upiId = String(gw.upi_id || "raja2580@fam");
      const upiIntent = String(gw.upi_intent || ("upi://pay?pa=" + encodeURIComponent(upiId) + "&pn=FamPay&tn=" + encodeURIComponent(activeOrderId) + "&am=" + encodeURIComponent(amtNum) + "&cu=INR"));
      const qrImgUrl = String(gw.qr_url || ("https://famgateway.in/api/qr-image.php?order_id=" + encodeURIComponent(activeOrderId)));

      if (ordEl) ordEl.textContent = activeOrderId;
      if (upiEl) upiEl.textContent = upiId;
      if (btnUpiEl) btnUpiEl.textContent = upiId;
      if (linkEl) linkEl.href = upiIntent;
      if (stEl) stEl.textContent = "● Waiting for payment...";

      if (qrBox) {
        const img = document.createElement("img");
        img.src = qrImgUrl;
        img.alt = "Order QR " + activeOrderId;
        qrBox.appendChild(img);
      }

      startCd();
      startPoll(activeOrderId);
      setTimeout(hideOtherModals, 100);
    } catch (err) {
      if (stEl) stEl.textContent = "⚠ Network error creating order";
    }
  };

  window.closeRajaScanPay = function() {
    stopAll();
    const modal = document.getElementById("rajaFgModal");
    if (modal) modal.classList.remove("open");
  };

  document.addEventListener("click", function(e) {
    const btn = e.target.closest("button, a");
    if (!btn || btn.closest("#rajaFgModal")) return;
    const txt = (btn.innerText || "").toLowerCase();
    if (
      txt.includes("proceed to pay") ||
      txt.includes("pay now") ||
      txt.includes("generate qr") ||
      txt.includes("add money") ||
      txt.includes("deposit now")
    ) {
      e.preventDefault();
      e.stopPropagation();
      if (typeof e.stopImmediatePropagation === "function") e.stopImmediatePropagation();
      window.openRajaScanPay(pickAmount());
    }
  }, true);

  document.addEventListener("DOMContentLoaded", function() {
    hideOtherModals();
    const closeTop = document.getElementById("rajaFgCloseTop");
    const cancelBtn = document.getElementById("rajaFgCancel");
    const regenBtn = document.getElementById("rajaFgRegen");
    const expClose = document.getElementById("rajaFgExpClose");
    const backdrop = document.getElementById("rajaFgModal");

    if (closeTop) closeTop.addEventListener("click", window.closeRajaScanPay);
    if (cancelBtn) cancelBtn.addEventListener("click", window.closeRajaScanPay);
    if (expClose) expClose.addEventListener("click", window.closeRajaScanPay);
    if (regenBtn) regenBtn.addEventListener("click", function() { window.openRajaScanPay(lastAmount); });
    if (backdrop) {
      backdrop.addEventListener("click", function(ev) {
        if (ev.target === backdrop) window.closeRajaScanPay();
      });
    }
  });
})();
</script>
'''

if "</body>" in src:
    src = src.replace("</body>", exact_fg_block + "\n</body>", 1)
else:
    src = src + "\n" + exact_fg_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Exact FamGateway order & qr_url modal installed.")
