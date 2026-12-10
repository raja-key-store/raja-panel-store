with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

start_tag = '<!-- START_RAJA_ACTION_BUTTONS -->'
end_tag = '<!-- END_RAJA_ACTION_BUTTONS -->'
if start_tag in html and end_tag in html:
    s = html.find(start_tag)
    e = html.find(end_tag) + len(end_tag)
    html = html[:s] + html[e:]

buttons_block = """<!-- START_RAJA_ACTION_BUTTONS -->
<style id="raja-action-btns-style">
  .raja-dual-action-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
    margin-bottom: 4px;
  }
  .raja-btn-panel-setup {
    padding: 11px 10px;
    border-radius: 12px;
    background: #091a24;
    border: 1px solid rgba(45, 212, 191, 0.55);
    color: #5eead4;
    font-weight: 800;
    font-size: 12px;
    letter-spacing: 0.03em;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    cursor: pointer;
    text-align: center;
  }
  .raja-btn-video-feedback {
    padding: 11px 10px;
    border-radius: 12px;
    background: #1b0918;
    border: 1px solid rgba(251, 113, 133, 0.55);
    color: #fda4af;
    font-weight: 800;
    font-size: 12px;
    letter-spacing: 0.03em;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    cursor: pointer;
    text-align: center;
  }
</style>
<script>
function rajaGetSupportLink() {
  const tgLink = document.querySelector('a[href*="t.me"], a[href*="telegram"], [onclick*="telegram"], [onclick*="t.me"]');
  if (tgLink) {
    const href = tgLink.getAttribute('href');
    if (href && href.startsWith('http')) return href;
  }
  return 'https://t.me/';
}

function rajaHandlePanelSetup(prodName) {
  const vidUrl = (window.PRODUCT_VIDEOS && window.PRODUCT_VIDEOS[prodName]) || '';
  if (vidUrl) {
    window.open(vidUrl, '_blank');
  } else {
    const url = rajaGetSupportLink();
    window.open(url, '_blank');
  }
}

function rajaHandleVideoFeedback(prodName) {
  const cardVid = document.querySelector('.raja-top-player-box video');
  if (cardVid && cardVid.src) {
    cardVid.scrollIntoView({ behavior: 'smooth', block: 'center' });
    cardVid.play().catch(() => {});
  } else {
    window.open(rajaGetSupportLink(), '_blank');
  }
}

function rajaInjectDualActionButtons() {
  const cards = (typeof rajaGetMainProductCards === 'function') ? rajaGetMainProductCards() : [];
  cards.forEach(card => {
    if (card.querySelector('.raja-dual-action-row')) return;

    const prodName = (typeof rajaGetProductNameFromCard === 'function')
      ? rajaGetProductNameFromCard(card)
      : 'Product';
    const encName = encodeURIComponent(prodName);

    // PURCHASE KEY বাটন খুঁজে তার ঠিক ওপরে বাটন দুটি বসানো
    const allButtons = Array.from(card.querySelectorAll('button'));
    const purchaseBtn = allButtons.find(b => (b.innerText || '').toUpperCase().includes('PURCHASE KEY'));

    const row = document.createElement('div');
    row.className = 'raja-dual-action-row';
    row.innerHTML = `
      <button type="button" class="raja-btn-panel-setup" onclick="rajaHandlePanelSetup(decodeURIComponent('${encName}'))">
        <span>PANEL FILE+SET UP</span>
      </button>
      <button type="button" class="raja-btn-video-feedback" onclick="rajaHandleVideoFeedback(decodeURIComponent('${encName}'))">
        <span>VIDEO / FEEDBACK</span>
      </button>
    `;

    if (purchaseBtn && purchaseBtn.parentElement) {
      purchaseBtn.parentElement.insertBefore(row, purchaseBtn);
    } else {
      const inner = card.querySelector('.p-4, .p-3, .card-body') || card;
      inner.appendChild(row);
    }
  });
}

window.addEventListener('DOMContentLoaded', () => {
  setTimeout(rajaInjectDualActionButtons, 350);
  setTimeout(rajaInjectDualActionButtons, 1100);
});
window.addEventListener('load', () => {
  setTimeout(rajaInjectDualActionButtons, 350);
  setTimeout(rajaInjectDualActionButtons, 1100);
});

const rajaActionBtnObserver = new MutationObserver(() => {
  clearTimeout(window._rajaBtnTimer);
  window._rajaBtnTimer = setTimeout(rajaInjectDualActionButtons, 140);
});
rajaActionBtnObserver.observe(document.documentElement, { childList: true, subtree: true });
</script>
<!-- END_RAJA_ACTION_BUTTONS -->"""

if "</body>" in html:
    html = html.replace("</body>", buttons_block + "\n</body>", 1)
else:
    html += "\n" + buttons_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Added PANEL FILE+SET UP and VIDEO / FEEDBACK buttons above PURCHASE KEY.")
