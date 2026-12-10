with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

start_tag = '<!-- START_RAJA_PLAN_TOGGLE -->'
end_tag = '<!-- END_RAJA_PLAN_TOGGLE -->'
if start_tag in html and end_tag in html:
    s = html.find(start_tag)
    e = html.find(end_tag) + len(end_tag)
    html = html[:s] + html[e:]

toggle_block = """<!-- START_RAJA_PLAN_TOGGLE -->
<style id="raja-plan-toggle-style">
  .raja-plan-drawer-hidden {
    display: none !important;
  }
</style>
<script>
function rajaFindPlanSectionInCard(card, purchaseBtn) {
  const children = Array.from(card.querySelectorAll('*'));
  for (const el of children) {
    if (el === card || el.contains(purchaseBtn) || purchaseBtn.contains(el)) continue;
    const txt = (el.innerText || '').trim();
    if (!txt) continue;
    const isPlanBlock =
      txt.includes('CHOOSE PLAN') ||
      txt.includes('SET QTY') ||
      (txt.includes('GET') && (txt.includes('₹') || txt.includes('HOURS') || txt.includes('DAY')) && txt.length < 700);
    if (isPlanBlock) {
      // সবচেয়ে বাইরের উপযুক্ত প্ল্যান কন্টেইনার নেওয়া (পুরো কার্ড বা ফিচার/বাটন যেন না লুকায়)
      if (!txt.includes('Headshot') && !txt.includes('PANEL FILE+SET UP') && !txt.includes('PURCHASE KEY')) {
        return el;
      }
    }
  }
  // যদি উপরের শর্তে না মেলে তবে PURCHASE KEY এর পরবর্তী ভাইবোন/ব্লক চেক করা
  let sib = purchaseBtn.nextElementSibling;
  while (sib) {
    const st = (sib.innerText || '').trim();
    if (st.includes('CHOOSE PLAN') || st.includes('GET') || st.includes('₹')) {
      return sib;
    }
    sib = sib.nextElementSibling;
  }
  return null;
}

function rajaInitAndBindPurchaseKeyToggle() {
  const cards = (typeof rajaGetMainProductCards === 'function') ? rajaGetMainProductCards() : [];
  cards.forEach(card => {
    const btns = Array.from(card.querySelectorAll('button'));
    const purchaseBtn = btns.find(b => (b.innerText || '').toUpperCase().includes('PURCHASE KEY'));
    if (!purchaseBtn) return;

    const planSec = rajaFindPlanSectionInCard(card, purchaseBtn);
    if (!planSec) return;

    // প্রথমবার লোড হলে লুকানো থাকবে, শুধু PURCHASE KEY চাপলে টগল হবে
    if (!planSec.hasAttribute('data-raja-plan-initialized')) {
      planSec.setAttribute('data-raja-plan-initialized', '1');
      planSec.classList.add('raja-plan-drawer-hidden');
    }

    if (!purchaseBtn.hasAttribute('data-raja-toggle-bound')) {
      purchaseBtn.setAttribute('data-raja-toggle-bound', '1');
      purchaseBtn.addEventListener('click', (ev) => {
        // মূল onclick ফাংশন চলার পর প্ল্যান সেকশন টগল করা
        setTimeout(() => {
          const isHidden = planSec.classList.contains('raja-plan-drawer-hidden');
          if (isHidden) {
            planSec.classList.remove('raja-plan-drawer-hidden');
          } else {
            planSec.classList.add('raja-plan-drawer-hidden');
          }
        }, 40);
      });
    }
  });
}

window.addEventListener('DOMContentLoaded', () => {
  setTimeout(rajaInitAndBindPurchaseKeyToggle, 300);
  setTimeout(rajaInitAndBindPurchaseKeyToggle, 950);
});
window.addEventListener('load', () => {
  setTimeout(rajaInitAndBindPurchaseKeyToggle, 300);
  setTimeout(rajaInitAndBindPurchaseKeyToggle, 950);
});

const rajaPlanObs = new MutationObserver(() => {
  clearTimeout(window._rajaPlanTimer);
  window._rajaPlanTimer = setTimeout(rajaInitAndBindPurchaseKeyToggle, 150);
});
rajaPlanObs.observe(document.documentElement, { childList: true, subtree: true });
</script>
<!-- END_RAJA_PLAN_TOGGLE -->"""

if "</body>" in html:
    html = html.replace("</body>", toggle_block + "\n</body>", 1)
else:
    html += "\n" + toggle_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Configured plan list to stay hidden until PURCHASE KEY is clicked.")
