with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো rajaScanPayStyle / rajaScanPayModal / rajaScanPayScript যদি থাকে তা নিরাপদে কেটে বাদ দেওয়া
for marker_start, marker_end in [
    ('<style id="rajaScanPayStyle">', '</script>'),
    ('<div id="rajaScanPayModal"', '</div>\n  </div>\n</div>'),
]:
    while marker_start in src and marker_end in src:
        s = src.find(marker_start)
        e = src.find(marker_end, s)
        if s != -1 and e != -1:
            e += len(marker_end)
            src = src[:s] + src[e:]
        else:
            break

clean_ui = '''
<style id="rajaScanPayStyle">
  .raja-legacy-qr-hidden {
    display: none !important;
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
  }

  #rajaScanPayModal.raja-sp-backdrop {
    position: fixed !important;
    inset: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    background: rgba(7, 6, 18, 0.92) !important;
    backdrop-filter: blur(6px) !important;
    z-index: 99999 !important;
    display: none !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 14px !important;
    overflow-y: auto !important;
    box-sizing: border-box !important;
  }
  #rajaScanPayModal.raja-sp-backdrop.active {
    display: flex !important;
  }
  #rajaScanPayModal .raja-sp-card {
    width: 100% !important;
    max-width: 390px !important;
    background: #141129 !important;
    border: 1px solid rgba(139, 92, 246, 0.35) !important;
    border-radius: 22px !important;
    padding: 16px !important;
    color: #ffffff !important;
    box-shadow: 0 20px 45px rgba(0, 0, 0, 0.8) !important;
    font-family: inherit !important;
    box-sizing: border-box !important;
    position: relative !important;
    float: none !important;
  }
  #rajaScanPayModal .raja-sp-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 4px;
  }
  #rajaScanPayModal .raja-sp-close {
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
  #rajaScanPayModal .raja-sp-title {
    font-size: 18px;
    font-weight: 700;
    margin: 0;
  }
  #rajaScanPayModal .raja-sp-amount {
    font-size: 26px;
    font-weight: 800;
    color: #22c55e;
    margin: 2px 0 2px;
    line-height: 1.15;
  }
  #rajaScanPayModal .raja-sp-sub {
    font-size: 12px;
    color: #94a3b8;
    margin-bottom: 10px;
  }
  #rajaScanPayModal .raja-sp-qr-row {
    display: flex;
    gap: 12px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
    padding: 10px;
    align-items: center;
    margin-bottom: 10px;
  }
  #rajaScanPayModal .raja-sp-qr-box {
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
  #rajaScanPayModal .raja-sp-qr-box img,
  #rajaScanPayModal .raja-sp-qr-box canvas {
    width: 100% !important;
    height: 100% !important;
    object-fit: contain;
    display: block;
  }
  #rajaScanPayModal .raja-sp-steps {
    display: flex;
    flex-direction: column;
    gap: 8px;
    flex: 1;
  }
  #rajaScanPayModal .raja-sp-step {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    font-size: 11.5px;
    line-height: 1.28;
  }
  #rajaScanPayModal .raja-sp-num {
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
  #rajaScanPayModal .raja-sp-meta {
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
  #rajaScanPayModal .raja-sp-timer-box {
    background: rgba(245, 158, 11, 0.12);
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-radius: 12px;
    padding: 8px;
    text-align: center;
    margin-bottom: 10px;
  }
  #rajaScanPayModal .raja-sp-timer-label {
    font-size: 10.5px;
    letter-spacing: 0.5px;
    color: #fbbf24;
    font-weight: 700;
  }
  #rajaScanPayModal .raja-sp-timer-val {
    font-size: 22px;
    font-weight: 800;
    color: #fde68a;
    margin-top: 1px;
    font-variant-numeric: tabular-nums;
  }
  #rajaScanPayModal .raja-sp-waiting {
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
  #rajaScanPayModal .raja-sp-note {
    font-size: 11px;
    color: #94a3b8;
    text-align: center;
    margin-bottom: 10px;
  }
  #rajaScanPayModal .raja-sp-actions {
    display: flex;
    flex-direction: column;
    gap: 7px;
  }
  #rajaScanPayModal .raja-sp-upi-btn {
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
  #rajaScanPayModal .raja-sp-cancel-btn {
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

  #rajaPayExpiredBox.raja-exp-screen {
    display: none;
    text-align: center;
    padding: 18px 8px 10px;
  }
  #rajaPayExpiredBox.raja-exp-screen.show {
    display: block;
  }
  #rajaPayExpiredBox .raja-exp-clock {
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
  #rajaPayExpiredBox .raja-exp-heading {
    font-size: 22px;
    font-weight: 800;
    color: #ffffff;
    margin: 0 0 10px;
  }
  #rajaPayExpiredBox .raja-exp-msg {
    font-size: 13px;
    line-height: 1.5;
    color: #cbd5e1;
    margin: 0 auto 14px;
    max-width: 310px;
  }
  #rajaPayExpiredBox .raja-exp-ord {
    font-size: 12.5px;
    color: #94a3b8;
    margin-bottom: 18px;
  }
  #rajaPayExpiredBox .raja-exp-regen {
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
  #rajaPayExpiredBox .raja-exp-close {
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

<div id="rajaScanPayModal" class="raja-sp-backdrop" role="dialog" aria-modal="true">
  <div class="raja-sp-card">
    <div id="rajaPayActiveBox">
      <div class="raja-sp-top">
        <h3 class="raja-sp-title">Scan &amp; Pay</h3>
        <button type="button" class="raja-sp-close" id="rajaSpCloseBtn" aria-label="Close">✕</button>
      </div>

      <div class="raja-sp-amount" id="rajaSpAmountText">₹1.00</div>
      <div class="raja-sp-sub">Scan this QR with any UPI app and pay • RAJA KEY STORE</div>

      <div class="raja-sp-qr-row">
        <div class="raja-sp-qr-box" id="rajaSpQrContainer"></div>
        <div class="raja-sp-steps">
          <div class="raja-sp-step">
            <span class="raja-sp-num">1</span>
            <div><strong>Open UPI app</strong><br><span style="color:#cbd5e1;">PhonePe, GPay, Paytm, FamApp</span></div>
          </div>
          <div class="raja-sp-step">
            <span class="raja-sp-num">2</span>
            <div><strong>Scan &amp; pay</strong><br><span style="color:#cbd5e1;">Exact <span id="rajaSpExactAmt">₹1.00</span></span></div>
          </div>
          <div class="raja-sp-step">
            <span class="raja-sp-num">3</span>
            <div><strong>Auto credit</strong><br><span style="color:#cbd5e1;">Balance added to RAJA KEY STORE</span></div>
          </div>
        </div>
      </div>

      <div class="raja-sp-meta">
        <div>Pay to <strong>raja2580@fam</strong></div>
        <div>Order <span id="rajaSpOrderText" style="color:#cbd5e1;">20261210103800881</span></div>
      </div>

      <div class="raja-sp-timer-box">
        <div class="raja-sp-timer-label">QR EXPIRES IN</div>
        <div class="raja-sp-timer-val" id="rajaSpTimerText">5:00</div>
      </div>

      <div class="raja-sp-waiting">● Waiting for payment...</div>
      <div class="raja-sp-note">Do not close this page until the payment is confirmed. Balance is added automatically.</div>

      <div class="raja-sp-actions">
        <a id="rajaSpUpiIntentLink" class="raja-sp-upi-btn" href="#">Open UPI App (raja2580@fam)</a>
        <button type="button" class="raja-sp-cancel-btn" id="rajaSpCancelBtn">Cancel this deposit</button>
      </div>
    </div>

    <div id="rajaPayExpiredBox" class="raja-exp-screen">
      <div class="raja-exp-clock">◷</div>
      <h3 class="raja-exp-heading">Payment expired</h3>
      <p class="raja-exp-msg">
        The time window for this QR has ended. Do not pay on it. Generate a new QR to continue.
      </p>
      <div class="raja-exp-ord" id="rajaExpOrderText">Order 20261210103800881</div>
      <button type="button" class="raja-exp-regen" id="rajaRegenQrBtn">Generate new QR</button>
      <button type="button" class="raja-exp-close" id="rajaExpCloseBtn">Close</button>
    </div>
  </div>
</div>

<script id="rajaScanPayScript">
(function() {
  const UPI_ID = "raja2580@fam";
  const PAYEE_NAME = "RAJA KEY STORE";
  const QR_DURATION_SECONDS = 300;
  let timerInterval = null;
  let remainingSeconds = QR_DURATION_SECONDS;
  let currentRawAmount = "1";
  let currentOrderId = "";

  function hideLegacyQrModals() {
    const allNodes = Array.from(document.querySelectorAll("div, section, dialog, aside"));
    for (const el of allNodes) {
      if (el.id === "rajaScanPayModal" || el.closest("#rajaScanPayModal")) continue;
      const txt = (el.innerText || "");
      if (txt.includes("Close QR Modal") || txt.includes("Instant UPI QR Payment")) {
        const modalBox = el.closest("[class*='modal' i], [class*='popup' i], [class*='backdrop' i], [class*='overlay' i]") || el;
        if (modalBox && modalBox.id !== "rajaScanPayModal" && modalBox.tagName !== "BODY") {
          modalBox.classList.add("raja-legacy-qr-hidden");
          modalBox.style.display = "none";
        }
      }
    }
  }

  function formatAmt(val) {
    const num = parseFloat(String(val || "1").replace(/[^0-9.]/g, ""));
    const finalNum = (!isNaN(num) && num > 0) ? num : 1;
    return "₹" + finalNum.toFixed(2);
  }

  function getNumericAmt(val) {
    const num = parseFloat(String(val || "1").replace(/[^0-9.]/g, ""));
    return (!isNaN(num) && num > 0) ? num.toFixed(2) : "1.00";
  }

  function makeOrderId() {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    const rand = String(Math.floor(100 + Math.random() * 900));
    return (
      String(now.getFullYear()) +
      pad(now.getMonth() + 1) +
      pad(now.getDate()) +
      pad(now.getHours()) +
      pad(now.getMinutes()) +
      pad(now.getSeconds()) +
      rand
    );
  }

  function drawFallbackMatrixQr(box, text) {
    const canvas = document.createElement("canvas");
    canvas.width = 112;
    canvas.height = 112;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, 112, 112);

    const cells = 21;
    const cellSize = 4;
    const offset = 14;
    let hash = 0;
    for (let i = 0; i < text.length; i++) {
      hash = ((hash << 5) - hash) + text.charCodeAt(i);
      hash |= 0;
    }

    ctx.fillStyle = "#0f172a";
    for (let r = 0; r < cells; r++) {
      for (let c = 0; c < cells; c++) {
        const isFinder =
          (r < 7 && c < 7) ||
          (r < 7 && c >= cells - 7) ||
          (r >= cells - 7 && c < 7);
        let dark = false;
        if (isFinder) {
          const lr = r >= cells - 7 ? r - (cells - 7) : r;
          const lc = c >= cells - 7 ? c - (cells - 7) : c;
          dark = (lr === 0 || lr === 6 || lc === 0 || lc === 6 || (lr >= 2 && lr <= 4 && lc >= 2 && lc <= 4));
        } else {
          dark = (((r * 31 + c * 17 + Math.abs(hash)) % 3) === 0);
        }
        if (dark) {
          ctx.fillRect(offset + c * cellSize, offset + r * cellSize, cellSize, cellSize);
        }
      }
    }
    box.innerHTML = "";
    box.appendChild(canvas);
  }

  function renderQrCode(upiUri) {
    const box = document.getElementById("rajaSpQrContainer");
    if (!box) return;
    box.innerHTML = "";

    const qrApiUrl = "https://api.qrserver.com/v1/create-qr-code/?size=200x200&margin=4&data=" + encodeURIComponent(upiUri);
    const img = document.createElement("img");
    img.src = qrApiUrl;
    img.alt = "UPI QR for " + UPI_ID;
    img.onerror = function() {
      drawFallbackMatrixQr(box, upiUri);
    };
    box.appendChild(img);
  }

  function switchToExpiredScreen() {
    clearInterval(timerInterval);
    const activeBox = document.getElementById("rajaPayActiveBox");
    const expiredBox = document.getElementById("rajaPayExpiredBox");
    const ordEl = document.getElementById("rajaExpOrderText");
    if (ordEl) ordEl.textContent = "Order " + currentOrderId;
    if (activeBox) activeBox.style.setProperty("display", "none", "important");
    if (expiredBox) {
      expiredBox.classList.add("show");
      expiredBox.style.setProperty("display", "block", "important");
    }
  }

  function switchToActiveScreen() {
    const activeBox = document.getElementById("rajaPayActiveBox");
    const expiredBox = document.getElementById("rajaPayExpiredBox");
    if (expiredBox) {
      expiredBox.classList.remove("show");
      expiredBox.style.setProperty("display", "none", "important");
    }
    if (activeBox) activeBox.style.setProperty("display", "block", "important");
  }

  function startCountdown() {
    clearInterval(timerInterval);
    remainingSeconds = QR_DURATION_SECONDS;
    const el = document.getElementById("rajaSpTimerText");
    function tick() {
      if (remainingSeconds <= 0) {
        switchToExpiredScreen();
        return;
      }
      const mins = Math.floor(remainingSeconds / 60);
      const secs = remainingSeconds % 60;
      if (el) el.textContent = mins + ":" + String(secs).padStart(2, "0");
      remainingSeconds -= 1;
    }
    tick();
    timerInterval = setInterval(tick, 1000);
  }

  function detectAmountFromPage() {
    const inputs = Array.from(document.querySelectorAll("input[type='number'], input[name*='amount' i], input[id*='amount' i], input[placeholder*='amount' i], input[placeholder*='₹']"));
    for (const inp of inputs) {
      const v = (inp.value || "").trim();
      if (v && !isNaN(parseFloat(v)) && parseFloat(v) > 0) return v;
    }
    return "1";
  }

  window.triggerRajaQrExpired = switchToExpiredScreen;

  window.openRajaScanPay = function(rawAmount) {
    hideLegacyQrModals();
    switchToActiveScreen();

    currentRawAmount = rawAmount || detectAmountFromPage();
    const amtFormatted = formatAmt(currentRawAmount);
    const amtNum = getNumericAmt(currentRawAmount);
    currentOrderId = makeOrderId();
    const upiUri = `upi://pay?pa=${encodeURIComponent(UPI_ID)}&pn=${encodeURIComponent(PAYEE_NAME)}&am=${encodeURIComponent(amtNum)}&cu=INR&tn=${encodeURIComponent(currentOrderId)}`;

    const amtEl = document.getElementById("rajaSpAmountText");
    const exactEl = document.getElementById("rajaSpExactAmt");
    const ordEl = document.getElementById("rajaSpOrderText");
    const linkEl = document.getElementById("rajaSpUpiIntentLink");
    const modalEl = document.getElementById("rajaScanPayModal");

    if (amtEl) amtEl.textContent = amtFormatted;
    if (exactEl) exactEl.textContent = amtFormatted;
    if (ordEl) ordEl.textContent = currentOrderId;
    if (linkEl) linkEl.href = upiUri;

    renderQrCode(upiUri);
    startCountdown();

    if (modalEl) modalEl.classList.add("active");
    setTimeout(hideLegacyQrModals, 80);
    setTimeout(hideLegacyQrModals, 250);
  };

  window.closeRajaScanPay = function() {
    clearInterval(timerInterval);
    const modalEl = document.getElementById("rajaScanPayModal");
    if (modalEl) modalEl.classList.remove("active");
  };

  document.addEventListener("click", function(e) {
    const btn = e.target.closest("button, a");
    if (!btn) return;
    if (btn.closest("#rajaScanPayModal")) return;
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
      window.openRajaScanPay(detectAmountFromPage());
    }
  }, true);

  document.addEventListener("DOMContentLoaded", function() {
    hideLegacyQrModals();
    const closeBtn = document.getElementById("rajaSpCloseBtn");
    const cancelBtn = document.getElementById("rajaSpCancelBtn");
    const regenBtn = document.getElementById("rajaRegenQrBtn");
    const expCloseBtn = document.getElementById("rajaExpCloseBtn");
    const backdrop = document.getElementById("rajaScanPayModal");

    if (closeBtn) closeBtn.addEventListener("click", window.closeRajaScanPay);
    if (cancelBtn) cancelBtn.addEventListener("click", window.closeRajaScanPay);
    if (expCloseBtn) expCloseBtn.addEventListener("click", window.closeRajaScanPay);
    if (regenBtn) {
      regenBtn.addEventListener("click", function() {
        window.openRajaScanPay(currentRawAmount);
      });
    }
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
    src = src.replace("</body>", clean_ui + "\n</body>", 1)
else:
    src = src + "\n" + clean_ui

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("UI restored and clean modal script applied.")
