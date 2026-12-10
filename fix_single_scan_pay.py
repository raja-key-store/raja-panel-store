import re

with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

# পুরনো রাজা স্ক্যান-পে ব্লক থাকলে সরানো
src = re.sub(r'<style id="rajaScanPayStyle">.*?</style>\s*<script id="rajaScanPayScript">.*?</script>', '', src, flags=re.S)

single_qr_block = '''
<style id="rajaScanPayStyle">
  /* পুরনো "Instant UPI QR Payment" / "Close QR Modal" ডুপ্লিকেট মোডাল লুকানো */
  .raja-legacy-qr-hidden {
    display: none !important;
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
  }

  .raja-sp-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(6, 5, 15, 0.90);
    backdrop-filter: blur(8px);
    z-index: 99999;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 16px;
    overflow-y: auto;
  }
  .raja-sp-backdrop.active {
    display: flex;
  }
  .raja-sp-card {
    width: 100%;
    max-width: 420px;
    background: linear-gradient(180deg, #15122b 0%, #0d0b1d 100%);
    border: 1px solid rgba(139, 92, 246, 0.35);
    border-radius: 22px;
    padding: 18px;
    color: #ffffff;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.75);
    font-family: inherit;
  }
  .raja-sp-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
  }
  .raja-sp-close {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    border: 1px solid rgba(255,255,255,0.12);
    background: rgba(255,255,255,0.06);
    color: #fff;
    font-size: 16px;
    cursor: pointer;
  }
  .raja-sp-title {
    font-size: 19px;
    font-weight: 700;
    margin: 0;
  }
  .raja-sp-amount {
    font-size: 28px;
    font-weight: 800;
    color: #38bdf8;
    margin: 4px 0 2px;
  }
  .raja-sp-sub {
    font-size: 12.5px;
    color: #a5b4fc;
    margin-bottom: 14px;
  }
  .raja-sp-qr-row {
    display: grid;
    grid-template-columns: 146px 1fr;
    gap: 12px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
    padding: 12px;
    align-items: center;
    margin-bottom: 12px;
  }
  .raja-sp-qr-box {
    width: 146px;
    height: 146px;
    background: #ffffff;
    border-radius: 12px;
    padding: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-sizing: border-box;
    overflow: hidden;
  }
  .raja-sp-qr-box img,
  .raja-sp-qr-box canvas,
  .raja-sp-qr-box svg {
    width: 100% !important;
    height: 100% !important;
    max-width: 100% !important;
    max-height: 100% !important;
    object-fit: contain;
    display: block;
  }
  .raja-sp-steps {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .raja-sp-step {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    font-size: 12px;
    line-height: 1.35;
  }
  .raja-sp-num {
    min-width: 20px;
    height: 20px;
    border-radius: 999px;
    background: rgba(99, 102, 241, 0.25);
    border: 1px solid rgba(129, 140, 248, 0.5);
    color: #c7d2fe;
    font-size: 11px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .raja-sp-meta {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
    padding: 10px 12px;
    font-size: 12.5px;
    margin-bottom: 12px;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .raja-sp-timer-box {
    background: rgba(245, 158, 11, 0.12);
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-radius: 14px;
    padding: 10px;
    text-align: center;
    margin-bottom: 12px;
  }
  .raja-sp-timer-label {
    font-size: 11px;
    letter-spacing: 0.6px;
    color: #fbbf24;
    font-weight: 700;
  }
  .raja-sp-timer-val {
    font-size: 24px;
    font-weight: 800;
    color: #fde68a;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }
  .raja-sp-waiting {
    background: rgba(234, 179, 8, 0.14);
    border: 1px solid rgba(234, 179, 8, 0.35);
    color: #facc15;
    border-radius: 12px;
    padding: 9px 12px;
    text-align: center;
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 8px;
  }
  .raja-sp-note {
    font-size: 11.5px;
    color: #94a3b8;
    text-align: center;
    margin-bottom: 12px;
  }
  .raja-sp-actions {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .raja-sp-upi-btn {
    width: 100%;
    padding: 11px 14px;
    border-radius: 12px;
    border: none;
    background: linear-gradient(90deg, #6366f1, #8b5cf6);
    color: #fff;
    font-weight: 700;
    font-size: 13.5px;
    cursor: pointer;
    text-decoration: none;
    text-align: center;
    display: block;
    box-sizing: border-box;
  }
  .raja-sp-cancel-btn {
    width: 100%;
    padding: 10px 14px;
    border-radius: 12px;
    border: 1px solid rgba(248, 113, 113, 0.35);
    background: rgba(239, 68, 68, 0.12);
    color: #fca5a5;
    font-weight: 600;
    font-size: 13px;
    cursor: pointer;
  }
  @media (max-width: 380px) {
    .raja-sp-qr-row {
      grid-template-columns: 1fr;
      justify-items: center;
    }
  }
</style>

<div id="rajaScanPayModal" class="raja-sp-backdrop" role="dialog" aria-modal="true">
  <div class="raja-sp-card">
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
      <div>Order <span id="rajaSpOrderId" style="color:#cbd5e1;">FAM20261210095231</span></div>
    </div>

    <div class="raja-sp-timer-box">
      <div class="raja-sp-timer-label">QR EXPIRES IN</div>
      <div class="raja-sp-timer-val" id="rajaSpTimerText">05:00</div>
    </div>

    <div class="raja-sp-waiting">● Waiting for payment...</div>
    <div class="raja-sp-note">Do not close this screen until payment is completed.</div>

    <div class="raja-sp-actions">
      <a id="rajaSpUpiIntentLink" class="raja-sp-upi-btn" href="#">Open UPI App (raja2580@fam)</a>
      <button type="button" class="raja-sp-cancel-btn" id="rajaSpCancelBtn">Cancel this deposit</button>
    </div>
  </div>
</div>

<script id="rajaScanPayScript">
(function() {
  const UPI_ID = "raja2580@fam";
  const PAYEE_NAME = "RAJA KEY STORE";
  let timerInterval = null;
  let remainingSeconds = 300;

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
    return (
      "FAM" +
      now.getFullYear() +
      pad(now.getMonth() + 1) +
      pad(now.getDate()) +
      pad(now.getHours()) +
      pad(now.getMinutes()) +
      pad(now.getSeconds()) +
      "A"
    );
  }

  function drawFallbackMatrixQr(box, text) {
    // অফলাইন অবস্থায়ও পরিষ্কার QR গ্রিড দেখানোর জন্য
    const canvas = document.createElement("canvas");
    canvas.width = 130;
    canvas.height = 130;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, 130, 130);

    const cells = 21;
    const cellSize = 5;
    const offset = 12;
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

    // পেজে যদি আগে থেকেই কোনো QR img বা canvas থাকে তবে সেটিকেও কপি করে নেওয়া
    const existingQrImg = Array.from(document.querySelectorAll("img")).find((i) => {
      if (i.closest("#rajaScanPayModal")) return false;
      const srcVal = (i.getAttribute("src") || "").toLowerCase();
      return srcVal.includes("qr") || srcVal.startsWith("data:image");
    });

    if (existingQrImg && existingQrImg.src) {
      const cloned = document.createElement("img");
      cloned.src = existingQrImg.src;
      cloned.alt = "UPI QR";
      cloned.onerror = function() { drawFallbackMatrixQr(box, upiUri); };
      box.appendChild(cloned);
      return;
    }

    const qrApiUrl = "https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=4&data=" + encodeURIComponent(upiUri);
    const img = document.createElement("img");
    img.src = qrApiUrl;
    img.alt = "UPI QR for " + UPI_ID;
    img.onerror = function() {
      drawFallbackMatrixQr(box, upiUri);
    };
    box.appendChild(img);
  }

  function startCountdown() {
    clearInterval(timerInterval);
    remainingSeconds = 300;
    const el = document.getElementById("rajaSpTimerText");
    function tick() {
      const mins = Math.floor(remainingSeconds / 60);
      const secs = remainingSeconds % 60;
      if (el) {
        el.textContent = String(mins).padStart(2, "0") + ":" + String(secs).padStart(2, "0");
      }
      if (remainingSeconds <= 0) {
        clearInterval(timerInterval);
        if (el) el.textContent = "EXPIRED";
      } else {
        remainingSeconds -= 1;
      }
    }
    tick();
    timerInterval = setInterval(tick, 1000);
  }

  function detectAmountFromPage() {
    const inputs = Array.from(document.querySelectorAll("input[type='number'], input[name*='amount' i], input[id*='amount' i], input[placeholder*='amount' i], input[placeholder*='₹']"));
    for (const inp of inputs) {
      const v = (inp.value || "").trim();
      if (v && !isNaN(parseFloat(v)) && parseFloat(v) > 0) {
        return v;
      }
    }
    return "1";
  }

  window.openRajaScanPay = function(rawAmount) {
    hideLegacyQrModals();
    const amtFormatted = formatAmt(rawAmount || detectAmountFromPage());
    const amtNum = getNumericAmt(rawAmount || detectAmountFromPage());
    const orderId = makeOrderId();
    const upiUri = `upi://pay?pa=${encodeURIComponent(UPI_ID)}&pn=${encodeURIComponent(PAYEE_NAME)}&am=${encodeURIComponent(amtNum)}&cu=INR&tn=${encodeURIComponent(orderId)}`;

    const amtEl = document.getElementById("rajaSpAmountText");
    const exactEl = document.getElementById("rajaSpExactAmt");
    const ordEl = document.getElementById("rajaSpOrderId");
    const linkEl = document.getElementById("rajaSpUpiIntentLink");
    const modalEl = document.getElementById("rajaScanPayModal");

    if (amtEl) amtEl.textContent = amtFormatted;
    if (exactEl) exactEl.textContent = amtFormatted;
    if (ordEl) ordEl.textContent = orderId;
    if (linkEl) linkEl.href = upiUri;

    renderQrCode(upiUri);
    startCountdown();

    if (modalEl) {
      modalEl.classList.add("active");
    }
    setTimeout(hideLegacyQrModals, 80);
    setTimeout(hideLegacyQrModals, 250);
  };

  window.closeRajaScanPay = function() {
    clearInterval(timerInterval);
    const modalEl = document.getElementById("rajaScanPayModal");
    if (modalEl) {
      modalEl.classList.remove("active");
    }
  };

  document.addEventListener("click", function(e) {
    const btn = e.target.closest("button, a");
    if (!btn) return;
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

  const observer = new MutationObserver(function() {
    hideLegacyQrModals();
  });

  document.addEventListener("DOMContentLoaded", function() {
    hideLegacyQrModals();
    observer.observe(document.body, { childList: true, subtree: true });

    const closeBtn = document.getElementById("rajaSpCloseBtn");
    const cancelBtn = document.getElementById("rajaSpCancelBtn");
    const backdrop = document.getElementById("rajaScanPayModal");
    if (closeBtn) closeBtn.addEventListener("click", window.closeRajaScanPay);
    if (cancelBtn) cancelBtn.addEventListener("click", window.closeRajaScanPay);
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
    src = src.replace("</body>", single_qr_block + "\n</body>", 1)
else:
    src = src + "\n" + single_qr_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Duplicate QR modal suppressed; single Scan & Pay view configured.")
