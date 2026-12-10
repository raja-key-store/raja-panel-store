import os
import sqlite3
import time

# 1. app.py-তে ডাইনামিক FamGateway Order + Status রাউট যোগ করা
app_path = "app.py"
if os.path.exists(app_path):
    with open(app_path, "r", encoding="utf-8") as f:
        app_src = f.read()

    if "from fam_and_key_engine import" not in app_src:
        app_src = (
            "from fam_and_key_engine import (\n"
            "    init_store_tables,\n"
            "    create_famgateway_order,\n"
            "    check_famgateway_order_status,\n"
            "    verify_famgateway_transaction,\n"
            "    fetch_key_from_external_api,\n"
            "    get_env,\n"
            ")\n"
            "init_store_tables()\n\n"
            + app_src
        )

    route_marker = "# === RAJA DYNAMIC FAMGATEWAY QR ROUTES ==="
    if route_marker not in app_src:
        extra_routes = f"""
{route_marker}
from flask import jsonify, request, session

@app.route("/api/raja/create-deposit", methods=["POST"])
def raja_create_deposit():
    data = request.get_json(silent=True) or request.form or {{}}
    try:
        amount = float(data.get("amount", 1))
    except (TypeError, ValueError):
        amount = 1.0
    if amount <= 0:
        return jsonify({{"ok": False, "error": "Invalid amount"}}), 400

    username = session.get("username") or data.get("username") or "RajaHalder1"
    try:
        gw_resp = create_famgateway_order(amount=amount, customer_name=username)
    except Exception as exc:
        return jsonify({{"ok": False, "error": f"FamGateway create-order failed: {{exc}}"}}), 502

    order_id = str(
        gw_resp.get("order_id")
        or gw_resp.get("id")
        or gw_resp.get("txn_id")
        or f"RAJA{{int(time.time())}}"
    ).strip()

    qr_url = str(gw_resp.get("qr_url") or gw_resp.get("qr") or gw_resp.get("qr_image") or "").strip()
    upi_intent = str(
        gw_resp.get("upi_intent")
        or gw_resp.get("upi_url")
        or gw_resp.get("intent")
        or ""
    ).strip()
    upi_id = str(gw_resp.get("upi_id") or get_env("UPI_ID", "raja2580@fam")).strip()

    try:
        conn = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db"))
        cur = conn.cursor()
        cur.execute(
            "INSERT OR IGNORE INTO deposits (username, order_id, amount, utr, status, created_at) VALUES (?, ?, ?, '', 'PENDING', ?)",
            (username, order_id, amount, int(time.time())),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass

    return jsonify({{
        "ok": True,
        "order_id": order_id,
        "amount": amount,
        "qr_url": qr_url,
        "upi_intent": upi_intent,
        "upi_id": upi_id,
        "raw": gw_resp,
    }})


@app.route("/api/raja/check-deposit", methods=["GET", "POST"])
def raja_check_deposit():
    data = request.get_json(silent=True) or request.args or {{}}
    order_id = str(data.get("order_id", "")).strip()
    if not order_id:
        return jsonify({{"ok": False, "status": "error", "error": "Missing order_id"}}), 400

    try:
        info = check_famgateway_order_status(order_id)
    except Exception as exc:
        return jsonify({{"ok": False, "status": "pending", "error": str(exc)}})

    st = str(info.get("status") or info.get("payment_status") or "pending").strip().lower()
    is_paid = bool(info.get("is_paid")) or st in ("paid", "success", "completed", "captured", "verified")
    is_expired = st in ("expired", "timeout", "cancelled", "failed")

    if is_paid:
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT username, amount, status FROM deposits WHERE order_id = ?", (order_id,))
        row = cur.fetchone()
        credited_now = False
        utr = str(info.get("utr") or info.get("bank_utr") or info.get("txn_id") or "").strip()

        if row:
            uname, amt, cur_status = row[0], float(row[1]), str(row[2] or "").upper()
            if cur_status != "PAID":
                cur.execute(
                    "UPDATE deposits SET status = 'PAID', utr = ? WHERE order_id = ?",
                    (utr, order_id),
                )
                cur.execute(
                    "UPDATE users SET balance = COALESCE(balance, 0) + ? WHERE username = ?",
                    (amt, uname),
                )
                conn.commit()
                credited_now = True
        conn.close()

        return jsonify({{
            "ok": True,
            "status": "paid",
            "credited": credited_now,
            "utr": utr,
            "order_id": order_id,
        }})

    if is_expired:
        return jsonify({{"ok": True, "status": "expired", "order_id": order_id}})

    return jsonify({{"ok": True, "status": st or "pending", "order_id": order_id}})
"""
        if 'if __name__ == "__main__":' in app_src:
            app_src = app_src.replace('if __name__ == "__main__":', extra_routes + '\n\nif __name__ == "__main__":', 1)
        else:
            app_src = app_src + "\n" + extra_routes

    with open(app_path, "w", encoding="utf-8") as f:
        f.write(app_src)

# 2. templates/index.html-এ প্রতি অর্ডারে নতুন স্ক্যানার (FamGateway create-order + status poll) জুড়ে দেওয়া
html_path = "templates/index.html"
with open(html_path, "r", encoding="utf-8") as f:
    src = f.read()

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

dynamic_block = '''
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
        <div>Pay to <strong id="rajaSpUpiText">raja2580@fam</strong></div>
        <div>Order <span id="rajaSpOrderText" style="color:#cbd5e1;">Generating...</span></div>
      </div>

      <div class="raja-sp-timer-box">
        <div class="raja-sp-timer-label">QR EXPIRES IN</div>
        <div class="raja-sp-timer-val" id="rajaSpTimerText">5:00</div>
      </div>

      <div class="raja-sp-waiting" id="rajaSpStatusBadge">● Waiting for payment...</div>
      <div class="raja-sp-note">Do not close this page until the payment is confirmed. Balance is added automatically.</div>

      <div class="raja-sp-actions">
        <a id="rajaSpUpiIntentLink" class="raja-sp-upi-btn" href="#">Open UPI App (<span id="rajaSpBtnUpi">raja2580@fam</span>)</a>
        <button type="button" class="raja-sp-cancel-btn" id="rajaSpCancelBtn">Cancel this deposit</button>
      </div>
    </div>

    <div id="rajaPayExpiredBox" class="raja-exp-screen">
      <div class="raja-exp-clock">◷</div>
      <h3 class="raja-exp-heading">Payment expired</h3>
      <p class="raja-exp-msg">
        The time window for this QR has ended. Do not pay on it. Generate a new QR to continue.
      </p>
      <div class="raja-exp-ord" id="rajaExpOrderText">Order -</div>
      <button type="button" class="raja-exp-regen" id="rajaRegenQrBtn">Generate new QR</button>
      <button type="button" class="raja-exp-close" id="rajaExpCloseBtn">Close</button>
    </div>
  </div>
</div>

<script id="rajaScanPayScript">
(function() {
  const DEFAULT_UPI_ID = "raja2580@fam";
  const PAYEE_NAME = "RAJA KEY STORE";
  const QR_DURATION_SECONDS = 300;
  let timerInterval = null;
  let pollInterval = null;
  let remainingSeconds = QR_DURATION_SECONDS;
  let currentRawAmount = "1";
  let currentOrderId = "";
  let currentUpiId = DEFAULT_UPI_ID;

  function stopLoops() {
    clearInterval(timerInterval);
    clearInterval(pollInterval);
  }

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

  function makeUniqueOrderId() {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    const rand = String(Math.floor(1000 + Math.random() * 9000));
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

  function renderDynamicQr(qrUrlOrUri) {
    const box = document.getElementById("rajaSpQrContainer");
    if (!box) return;
    box.innerHTML = "";

    const isDirectImage = /^https?:\/\/.*\.(png|jpg|jpeg|webp|gif)(\?.*)?$/i.test(qrUrlOrUri) || qrUrlOrUri.includes("create-qr-code") || qrUrlOrUri.includes("/qr");
    const imgSrc = isDirectImage
      ? qrUrlOrUri
      : "https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=4&data=" + encodeURIComponent(qrUrlOrUri);

    const img = document.createElement("img");
    img.src = imgSrc;
    img.alt = "Dynamic Order QR";
    img.onerror = function() {
      drawFallbackMatrixQr(box, qrUrlOrUri);
    };
    box.appendChild(img);
  }

  function switchToExpiredScreen() {
    stopLoops();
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
    if (activeBox) {
      activeBox.style.setProperty("display", "block", "important");
    }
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

  function startStatusPolling(orderId) {
    clearInterval(pollInterval);
    pollInterval = setInterval(async function() {
      if (!orderId) return;
      try {
        const res = await fetch("/api/raja/check-deposit?order_id=" + encodeURIComponent(orderId), {
          cache: "no-store"
        });
        const data = await res.json();
        if (data && data.status === "paid") {
          stopLoops();
          const badge = document.getElementById("rajaSpStatusBadge");
          if (badge) badge.textContent = "✔ Payment confirmed! Updating balance...";
          setTimeout(function() {
            window.location.reload();
          }, 900);
        } else if (data && data.status === "expired") {
          switchToExpiredScreen();
        }
      } catch (e) {
        // নেটওয়ার্ক সমস্যা হলে পরের পোলিং-এ আবার চেক করবে
      }
    }, 3000);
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

  window.openRajaScanPay = async function(rawAmount) {
    hideLegacyQrModals();
    switchToActiveScreen();
    stopLoops();

    currentRawAmount = rawAmount || detectAmountFromPage();
    const amtFormatted = formatAmt(currentRawAmount);
    const amtNum = getNumericAmt(currentRawAmount);
    currentOrderId = makeUniqueOrderId();
    currentUpiId = DEFAULT_UPI_ID;

    let upiUri = `upi://pay?pa=${encodeURIComponent(currentUpiId)}&pn=${encodeURIComponent(PAYEE_NAME)}&am=${encodeURIComponent(amtNum)}&cu=INR&tn=${encodeURIComponent(currentOrderId)}`;
    let qrSource = upiUri;

    const amtEl = document.getElementById("rajaSpAmountText");
    const exactEl = document.getElementById("rajaSpExactAmt");
    const ordEl = document.getElementById("rajaSpOrderText");
    const upiEl = document.getElementById("rajaSpUpiText");
    const btnUpiEl = document.getElementById("rajaSpBtnUpi");
    const linkEl = document.getElementById("rajaSpUpiIntentLink");
    const badgeEl = document.getElementById("rajaSpStatusBadge");
    const modalEl = document.getElementById("rajaScanPayModal");

    if (amtEl) amtEl.textContent = amtFormatted;
    if (exactEl) exactEl.textContent = amtFormatted;
    if (ordEl) ordEl.textContent = currentOrderId;
    if (upiEl) upiEl.textContent = currentUpiId;
    if (btnUpiEl) btnUpiEl.textContent = currentUpiId;
    if (linkEl) linkEl.href = upiUri;
    if (badgeEl) badgeEl.textContent = "● Generating order scanner...";
    if (modalEl) modalEl.classList.add("active");

    try {
      const resp = await fetch("/api/raja/create-deposit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ amount: parseFloat(amtNum) })
      });
      const gw = await resp.json();
      if (gw && gw.ok) {
        if (gw.order_id) currentOrderId = String(gw.order_id);
        if (gw.upi_id) currentUpiId = String(gw.upi_id);
        if (gw.upi_intent) upiUri = String(gw.upi_intent);
        else upiUri = `upi://pay?pa=${encodeURIComponent(currentUpiId)}&pn=${encodeURIComponent(PAYEE_NAME)}&am=${encodeURIComponent(amtNum)}&cu=INR&tn=${encodeURIComponent(currentOrderId)}`;
        qrSource = gw.qr_url || upiUri;
      }
    } catch (err) {
      // ব্যাকএন্ড অফলাইন/লোকাল টেস্ট হলে ইউনিক অর্ডার QR রেন্ডার করবে
    }

    if (ordEl) ordEl.textContent = currentOrderId;
    if (upiEl) upiEl.textContent = currentUpiId;
    if (btnUpiEl) btnUpiEl.textContent = currentUpiId;
    if (linkEl) linkEl.href = upiUri;
    if (badgeEl) badgeEl.textContent = "● Waiting for payment...";

    renderDynamicQr(qrSource);
    startCountdown();
    startStatusPolling(currentOrderId);

    setTimeout(hideLegacyQrModals, 80);
    setTimeout(hideLegacyQrModals, 250);
  };

  window.closeRajaScanPay = function() {
    stopLoops();
    const modalEl = document.getElementById("rajaScanPayModal");
    if (modalEl) {
      modalEl.classList.remove("active");
    }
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
    src = src.replace("</body>", dynamic_block + "\n</body>", 1)
else:
    src = src + "\n" + dynamic_block

with open(html_path, "w", encoding="utf-8") as f:
    f.write(src)

print("Dynamic FamGateway QR & status wiring completed.")
