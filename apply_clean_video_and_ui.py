with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# আগের readd_video_and_clean_ui ব্লক থাকলে পরিষ্কার করে নতুন করে বসানো
start_marker = '<input type="file" id="hiddenProductVideoInput"'
end_marker = '</script>\n<!-- END_RAJA_VIDEO_UI -->'

if start_marker in html:
    s_idx = html.find(start_marker)
    e_idx = html.find(end_marker)
    if e_idx != -1:
        html = html[:s_idx] + html[e_idx + len(end_marker):]

clean_block = """<input type="file" id="hiddenProductVideoInput" accept="video/mp4,video/webm,video/ogg,video/*" class="hidden" />
<style id="raja-clean-ui-style">
  .raja-card-video-wrap {
    margin-bottom: 12px;
    border-radius: 12px;
    overflow: hidden;
    background: #080d1a;
    border: 1px solid rgba(34, 211, 238, 0.28);
    max-width: 100%;
  }
  .raja-card-video-wrap video {
    width: 100%;
    max-height: 220px;
    display: block;
    background: #000;
    object-fit: cover;
  }
  .raja-big-title {
    font-size: 15px !important;
    line-height: 1.35 !important;
    white-space: normal !important;
    word-break: break-word !important;
  }
  .raja-big-text {
    font-size: 13px !important;
    line-height: 1.35 !important;
  }
</style>
<script>
window.PRODUCT_VIDEOS = window.PRODUCT_VIDEOS || {};
window._rajaPendingVidProd = null;

async function rajaLoadVideos() {
  try {
    const r = await fetch('/api/product-videos', { cache: 'no-store' });
    const d = await r.json();
    if (d && d.videos) window.PRODUCT_VIDEOS = d.videos;
  } catch (e) {}
}

function rajaIsAdmin() {
  const u = window.CURRENT_USER || window.currentUser || window.user || {};
  if (String(u.role || '').toLowerCase() === 'admin') return true;
  const adminBtn = document.querySelector('[onclick*="admin"], [data-tab="admin"], #navAdmin, .admin-badge');
  return Boolean(adminBtn && getComputedStyle(adminBtn).display !== 'none');
}

function rajaPickVideo(prodName) {
  window._rajaPendingVidProd = prodName;
  const inp = document.getElementById('hiddenProductVideoInput');
  if (!inp) return;
  inp.value = '';
  inp.onchange = async () => {
    const f = inp.files && inp.files[0];
    if (!f || !window._rajaPendingVidProd) return;
    const fd = new FormData();
    fd.append('product_name', window._rajaPendingVidProd);
    fd.append('video_file', f);
    const r = await fetch('/api/admin/product-video', { method: 'POST', body: fd });
    const d = await r.json().catch(() => ({}));
    if (r.ok && d.ok) {
      window.PRODUCT_VIDEOS[window._rajaPendingVidProd] = d.video_url;
      rajaApplyAllUI();
    } else {
      alert(d.error || 'Upload failed');
    }
  };
  inp.click();
}

async function rajaDeleteVideo(prodName) {
  if (!confirm('Remove video for ' + prodName + '?')) return;
  const r = await fetch('/api/admin/product-video/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_name: prodName })
  });
  const d = await r.json().catch(() => ({}));
  if (r.ok && d.ok) {
    delete window.PRODUCT_VIDEOS[prodName];
    rajaApplyAllUI();
  } else {
    alert(d.error || 'Delete failed');
  }
}

function rajaFindProductCards() {
  const candidates = new Set();
  document.querySelectorAll('[data-name], [data-product-name], .product-item, .product-card').forEach(el => {
    if (el.querySelector('button') || el.textContent.includes('PURCHASE KEY') || el.textContent.includes('GET')) {
      candidates.add(el);
    }
  });
  if (candidates.size === 0) {
    document.querySelectorAll('div').forEach(el => {
      const txt = el.innerText || '';
      if (txt.includes('PURCHASE KEY') && txt.length < 1500 && el.children.length >= 2) {
        const hasChildCard = Array.from(el.children).some(ch => (ch.innerText || '').includes('PURCHASE KEY'));
        if (!hasChildCard) candidates.add(el);
      }
    });
  }
  return Array.from(candidates);
}

function rajaExtractCardName(card) {
  const attr = (card.getAttribute('data-name') || card.getAttribute('data-product-name') || '').trim();
  if (attr) return attr;
  const h = card.querySelector('h1, h2, h3, h4, h5');
  if (h && h.innerText.trim()) return h.innerText.trim();
  return 'Product';
}

function rajaApplyAllUI() {
  const cards = rajaFindProductCards();
  const isAdmin = rajaIsAdmin();

  cards.forEach((card, idx) => {
    const prodName = rajaExtractCardName(card);
    const enc = encodeURIComponent(prodName);
    const vidUrl = window.PRODUCT_VIDEOS[prodName] || '';

    // বড় ফন্ট ও ellipsis (...) সরানো
    card.querySelectorAll('.truncate, [class*="truncate"]').forEach(el => {
      el.classList.remove('truncate');
      el.classList.add('raja-big-title');
    });
    card.querySelectorAll('h3, h4, .text-xs, .text-\\[11px\\], .text-\\[10px\\]').forEach(el => {
      if (el.closest('.raja-card-video-wrap')) return;
      el.classList.add('raja-big-text');
    });

    // পুরনো ভিডিও বক্স সরিয়ে একদম ওপরে নতুন করে বসানো
    const oldWrap = card.querySelector('.raja-card-video-wrap');
    if (oldWrap) oldWrap.remove();

    if (!vidUrl && !isAdmin) return;

    const wrap = document.createElement('div');
    wrap.className = 'raja-card-video-wrap';
    wrap.setAttribute('data-vid-idx', idx);

    if (vidUrl) {
      wrap.innerHTML = `
        <video src="${vidUrl}" controls playsinline preload="metadata"></video>
        <div class="px-3 py-2 flex items-center justify-between gap-2 bg-[#0b1326] border-t border-white/10 flex-wrap">
          <span class="text-xs font-bold text-emerald-300 raja-big-text"><i class="fa-solid fa-circle-play mr-1"></i>${prodName}</span>
          ${isAdmin ? `
            <div class="flex items-center gap-2">
              <button type="button" onclick="rajaPickVideo(decodeURIComponent('${enc}'))" class="px-2.5 py-1 rounded-lg bg-cyan-500/20 border border-cyan-400/50 text-cyan-200 text-xs font-bold">Change Video</button>
              <button type="button" onclick="rajaDeleteVideo(decodeURIComponent('${enc}'))" class="px-2.5 py-1 rounded-lg bg-rose-500/20 border border-rose-400/50 text-rose-200 text-xs font-bold">Remove</button>
            </div>
          ` : ''}
        </div>
      `;
    } else if (isAdmin) {
      wrap.innerHTML = `
        <div class="px-3 py-2.5 flex items-center justify-between gap-2 bg-[#0b1326] flex-wrap">
          <span class="text-xs text-gray-200 font-medium raja-big-text"><i class="fa-solid fa-video mr-1.5 text-cyan-400"></i>No video set yet for ${prodName}</span>
          <button type="button" onclick="rajaPickVideo(decodeURIComponent('${enc}'))" class="px-3 py-1.5 rounded-lg bg-cyan-500/25 border border-cyan-400/50 text-cyan-200 text-xs font-extrabold">Upload Video</button>
        </div>
      `;
    }

    const inner = card.querySelector('.p-4, .p-3, .card-body') || card;
    inner.insertBefore(wrap, inner.firstChild);
  });
}

window.addEventListener('load', async () => {
  await rajaLoadVideos();
  rajaApplyAllUI();
  setTimeout(rajaApplyAllUI, 500);
  setTimeout(rajaApplyAllUI, 1500);
});

const rajaObserver = new MutationObserver(() => {
  clearTimeout(window._rajaVidTimer);
  window._rajaVidTimer = setTimeout(rajaApplyAllUI, 120);
});
rajaObserver.observe(document.documentElement, { childList: true, subtree: true });
</script>
<!-- END_RAJA_VIDEO_UI -->"""

if "</body>" in html:
    html = html.replace("</body>", clean_block + "\n</body>", 1)
else:
    html += "\n" + clean_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Applied clean video-on-top + larger font + ellipsis removal.")
