with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# আগের injected video/ui ব্লক থাকলে পরিষ্কার করা
for s_tag, e_tag in [
    ('<input type="file" id="hiddenProductVideoInput"', '<!-- END_RAJA_VIDEO_UI -->'),
    ('<div class="max-w-3xl mx-auto px-3 pb-24 w-full box-border overflow-x-hidden">\n  <div id="resellerPriceEditorBox"', '</script>\n</div>')
]:
    if s_tag in html and e_tag in html:
        si = html.find(s_tag)
        ei = html.find(e_tag) + len(e_tag)
        html = html[:si] + html[ei:]

exact_ui_code = """
<input type="file" id="rajaVideoPickerInput" accept="video/mp4,video/webm,video/ogg,video/*" class="hidden" />
<style id="raja-exact-ref-style">
  html, body { max-width: 100vw; overflow-x: hidden !important; }
  .raja-top-player-box {
    margin-bottom: 12px;
    border-radius: 14px;
    overflow: hidden;
    background: #070c18;
    border: 1px solid rgba(255, 255, 255, 0.12);
    max-width: 100%;
  }
  .raja-top-player-box video {
    width: 100%;
    max-height: 230px;
    display: block;
    background: #000;
    object-fit: cover;
  }
  .raja-prod-heading-clean {
    font-size: 16px !important;
    line-height: 1.35 !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    word-break: break-word !important;
  }
  .raja-clean-label {
    font-size: 13px !important;
    line-height: 1.35 !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
  }
</style>
<script>
window.PRODUCT_VIDEOS = window.PRODUCT_VIDEOS || {};
window._rajaCurrentVideoTarget = null;

async function rajaSyncProductVideos() {
  for (const ep of ['/api/product-videos', '/api/product_videos']) {
    try {
      const r = await fetch(ep, { cache: 'no-store' });
      if (!r.ok) continue;
      const d = await r.json();
      if (d && typeof d.videos === 'object' && d.videos) {
        window.PRODUCT_VIDEOS = Object.assign({}, window.PRODUCT_VIDEOS, d.videos);
        return;
      }
    } catch (e) {}
  }
}

function rajaHasAdminAccess() {
  const u = window.CURRENT_USER || window.currentUser || window.user || {};
  if (String(u.role || '').toLowerCase() === 'admin') return true;
  const adminNav = document.querySelector('#navAdmin, [data-tab="admin"], [onclick*="admin"]');
  if (adminNav && adminNav.offsetParent !== null) return true;
  return (document.body.innerText || '').includes('Add Store Product Plan');
}

function rajaTriggerVideoUpload(productName) {
  window._rajaCurrentVideoTarget = productName;
  const inp = document.getElementById('rajaVideoPickerInput');
  if (!inp) return;
  inp.value = '';
  inp.onchange = async () => {
    const file = inp.files && inp.files[0];
    if (!file || !window._rajaCurrentVideoTarget) return;
    const fd = new FormData();
    fd.append('product_name', window._rajaCurrentVideoTarget);
    fd.append('video_file', file);
    const r = await fetch('/api/admin/product-video', { method: 'POST', body: fd });
    const d = await r.json().catch(() => ({}));
    if (r.ok && d.ok) {
      window.PRODUCT_VIDEOS[window._rajaCurrentVideoTarget] = d.video_url;
      rajaApplyVideoReferenceUI();
    } else {
      alert(d.error || 'Failed to upload video');
    }
  };
  inp.click();
}

async function rajaTriggerVideoDelete(productName) {
  if (!confirm('Remove video for ' + productName + '?')) return;
  const r = await fetch('/api/admin/product-video/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_name: productName })
  });
  const d = await r.json().catch(() => ({}));
  if (r.ok && d.ok) {
    delete window.PRODUCT_VIDEOS[productName];
    rajaApplyVideoReferenceUI();
  } else {
    alert(d.error || 'Failed to remove video');
  }
}

function rajaGetMainProductCards() {
  const results = [];
  const seen = new Set();
  for (const el of document.querySelectorAll('div')) {
    if (seen.has(el)) continue;
    const txt = el.innerText || '';
    const hasPurchase = txt.includes('PURCHASE KEY');
    const hasHeadingOrFeat = txt.includes('Headshot') || txt.includes('Location') || txt.includes('Nonroot') || txt.includes('Safe');
    if (!hasPurchase || !hasHeadingOrFeat) continue;
    if (txt.length > 2600) continue;
    const hasInnerCard = Array.from(el.querySelectorAll('div')).some(sub => {
      if (sub === el) return false;
      const st = sub.innerText || '';
      return st.includes('PURCHASE KEY') && (st.includes('Headshot') || st.includes('Location') || st.includes('Nonroot') || st.includes('Safe'));
    });
    if (!hasInnerCard) {
      seen.add(el);
      results.push(el);
    }
  }
  return results;
}

function rajaGetProductNameFromCard(card) {
  const attr = (card.getAttribute('data-name') || card.getAttribute('data-product-name') || '').trim();
  if (attr) return attr;
  const h = card.querySelector('h1, h2, h3, h4, h5');
  if (h && h.innerText.trim()) {
    return h.innerText.replace(/ONLINE\\s*•\\s*SAFE/i, '').trim();
  }
  return 'Product';
}

function rajaApplyVideoReferenceUI() {
  const cards = rajaGetMainProductCards();
  const isAdmin = rajaHasAdminAccess();

  cards.forEach(card => {
    const prodName = rajaGetProductNameFromCard(card);
    const enc = encodeURIComponent(prodName);
    const vidUrl = window.PRODUCT_VIDEOS[prodName] || '';

    // ডট ডট (...) রিমুভ ও বড় ফন্ট
    card.querySelectorAll('.truncate, [class*="truncate"]').forEach(el => {
      el.classList.remove('truncate');
      el.classList.add('raja-clean-label');
    });
    card.querySelectorAll('h3, h4').forEach(h => {
      h.classList.add('raja-prod-heading-clean');
    });

    // পুরনো ভিডিও বক্স সরিয়ে কার্ডের একদম ওপরে বসানো
    const existing = card.querySelector('.raja-top-player-box');
    if (existing) existing.remove();

    if (!vidUrl && !isAdmin) return;

    const box = document.createElement('div');
    box.className = 'raja-top-player-box';

    if (vidUrl) {
      box.innerHTML = `
        <video src="${vidUrl}" controls playsinline preload="metadata"></video>
        ${isAdmin ? `
          <div class="px-3 py-2 flex items-center justify-between gap-2 bg-[#0b1326] border-t border-white/10 flex-wrap">
            <span class="text-xs font-bold text-emerald-300 raja-clean-label"><i class="fa-solid fa-circle-play mr-1"></i>${prodName}</span>
            <div class="flex items-center gap-2">
              <button type="button" onclick="rajaTriggerVideoUpload(decodeURIComponent('${enc}'))" class="px-2.5 py-1 rounded-lg bg-cyan-500/20 border border-cyan-400/50 text-cyan-200 text-xs font-bold">Change Video</button>
              <button type="button" onclick="rajaTriggerVideoDelete(decodeURIComponent('${enc}'))" class="px-2.5 py-1 rounded-lg bg-rose-500/20 border border-rose-400/50 text-rose-200 text-xs font-bold">Remove</button>
            </div>
          </div>
        ` : ''}
      `;
    } else if (isAdmin) {
      box.innerHTML = `
        <div class="px-3 py-2.5 flex items-center justify-between gap-2 bg-[#0b1326] flex-wrap">
          <span class="text-xs text-gray-200 font-semibold raja-clean-label"><i class="fa-solid fa-video mr-1.5 text-cyan-400"></i>No video set yet for ${prodName}</span>
          <button type="button" onclick="rajaTriggerVideoUpload(decodeURIComponent('${enc}'))" class="px-3 py-1.5 rounded-lg bg-cyan-500/25 border border-cyan-400/50 text-cyan-200 text-xs font-extrabold">Upload Video</button>
        </div>
      `;
    }

    const inner = card.querySelector('.p-4, .p-3, .card-body') || card;
    inner.insertBefore(box, inner.firstChild);
  });
}

async function rajaInitExactVideoFlow() {
  await rajaSyncProductVideos();
  rajaApplyVideoReferenceUI();
  setTimeout(rajaApplyVideoReferenceUI, 400);
  setTimeout(rajaApplyVideoReferenceUI, 1200);
}

window.addEventListener('DOMContentLoaded', rajaInitExactVideoFlow);
window.addEventListener('load', rajaInitExactVideoFlow);

const rajaCardWatcher = new MutationObserver(() => {
  clearTimeout(window._rajaCardWatchTimer);
  window._rajaCardWatchTimer = setTimeout(rajaApplyVideoReferenceUI, 120);
});
rajaCardWatcher.observe(document.documentElement, { childList: true, subtree: true });
</script>
<!-- END_RAJA_EXACT_VIDEO_UI -->
"""

if "<!-- END_RAJA_EXACT_VIDEO_UI -->" not in html:
    if "</body>" in html:
        html = html.replace("</body>", exact_ui_code + "\n</body>", 1)
    else:
        html += "\n" + exact_ui_code

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Applied exact video reference layout cleanly.")
