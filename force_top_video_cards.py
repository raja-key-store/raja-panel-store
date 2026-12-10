with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

start_tag = '<input type="file" id="hiddenProductVideoInput"'
end_tag = '<!-- END_RAJA_VIDEO_UI -->'
if start_tag in html and end_tag in html:
    s = html.find(start_tag)
    e = html.find(end_tag) + len(end_tag)
    html = html[:s] + html[e:]

forced_block = """<input type="file" id="hiddenProductVideoInput" accept="video/mp4,video/webm,video/ogg,video/*" class="hidden" />
<style id="raja-force-top-style">
  .raja-top-vid-card-box {
    margin-bottom: 12px;
    border-radius: 12px;
    overflow: hidden;
    background: #080d1a;
    border: 1px solid rgba(34, 211, 238, 0.35);
    max-width: 100%;
  }
  .raja-top-vid-card-box video {
    width: 100%;
    max-height: 220px;
    display: block;
    background: #000;
    object-fit: cover;
  }
  .raja-card-title-big {
    font-size: 15px !important;
    line-height: 1.35 !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
  }
</style>
<script>
window.PRODUCT_VIDEOS = window.PRODUCT_VIDEOS || {};
window._rajaVidTarget = null;

async function rajaFetchAllVideos() {
  for (const ep of ['/api/product-videos', '/api/product_videos']) {
    try {
      const res = await fetch(ep, { cache: 'no-store' });
      if (!res.ok) continue;
      const data = await res.json();
      if (data && typeof data.videos === 'object' && data.videos) {
        window.PRODUCT_VIDEOS = Object.assign({}, window.PRODUCT_VIDEOS, data.videos);
        return;
      }
    } catch (e) {}
  }
}

function rajaUserIsAdmin() {
  const u = window.CURRENT_USER || window.currentUser || window.user || {};
  if (String(u.role || '').toLowerCase() === 'admin') return true;
  const bodyText = (document.body.innerText || '');
  const adminTab = document.querySelector('#navAdmin, [data-tab="admin"], [onclick*="admin"]');
  if (adminTab && adminTab.offsetParent !== null) return true;
  return bodyText.includes('ADMIN') && bodyText.includes('Add Store Product Plan');
}

function rajaOpenVideoPicker(prodName) {
  window._rajaVidTarget = prodName;
  const input = document.getElementById('hiddenProductVideoInput');
  if (!input) return;
  input.value = '';
  input.onchange = async () => {
    const file = input.files && input.files[0];
    if (!file || !window._rajaVidTarget) return;
    const fd = new FormData();
    fd.append('product_name', window._rajaVidTarget);
    fd.append('video_file', file);
    const res = await fetch('/api/admin/product-video', { method: 'POST', body: fd });
    const data = await res.json().catch(() => ({}));
    if (res.ok && data.ok) {
      window.PRODUCT_VIDEOS[window._rajaVidTarget] = data.video_url;
      rajaRenderAllCardVideos();
    } else {
      alert(data.error || 'Video upload failed');
    }
  };
  input.click();
}

async function rajaRemoveCardVideo(prodName) {
  if (!confirm('Remove video for ' + prodName + '?')) return;
  const res = await fetch('/api/admin/product-video/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_name: prodName })
  });
  const data = await res.json().catch(() => ({}));
  if (res.ok && data.ok) {
    delete window.PRODUCT_VIDEOS[prodName];
    rajaRenderAllCardVideos();
  } else {
    alert(data.error || 'Failed to delete video');
  }
}

function rajaLocateStoreCards() {
  const found = [];
  const seen = new Set();
  const allDivs = Array.from(document.querySelectorAll('div'));
  for (const el of allDivs) {
    if (seen.has(el)) continue;
    const txt = el.innerText || '';
    const hasPurchaseBtn = txt.includes('PURCHASE KEY') || txt.includes('GET');
    const hasPlanHint = txt.includes('CHOOSE PLAN') || txt.includes('HOURS') || txt.includes('DAY') || txt.includes('₹');
    if (!hasPurchaseBtn || !hasPlanHint) continue;
    if (txt.length > 2200) continue;
    const nested = Array.from(el.querySelectorAll('div')).some(sub => {
      if (sub === el) return false;
      const st = sub.innerText || '';
      return (st.includes('PURCHASE KEY') || st.includes('GET')) && (st.includes('CHOOSE PLAN') || st.includes('HOURS') || st.includes('DAY'));
    });
    if (!nested) {
      seen.add(el);
      found.push(el);
    }
  }
  return found;
}

function rajaGetCardProductTitle(card) {
  const attr = (card.getAttribute('data-name') || card.getAttribute('data-product-name') || '').trim();
  if (attr) return attr;
  const heading = card.querySelector('h1, h2, h3, h4, h5');
  if (heading && heading.innerText.trim()) {
    return heading.innerText.replace(/ONLINE\s*•\s*SAFE/i, '').trim();
  }
  return 'Product';
}

function rajaRenderAllCardVideos() {
  const cards = rajaLocateStoreCards();
  const isAdmin = rajaUserIsAdmin();

  cards.forEach(card => {
    const prodName = rajaGetCardProductTitle(card);
    const encName = encodeURIComponent(prodName);
    const vidUrl = window.PRODUCT_VIDEOS[prodName] || '';

    // বড় ফন্ট ও ডট ডট (...) দূর করা
    card.querySelectorAll('.truncate, [class*="truncate"]').forEach(n => {
      n.classList.remove('truncate');
      n.classList.add('raja-card-title-big');
    });
    card.querySelectorAll('h3, h4').forEach(h => {
      h.classList.add('raja-card-title-big');
    });

    const oldBox = card.querySelector('.raja-top-vid-card-box');
    if (oldBox) oldBox.remove();

    if (!vidUrl && !isAdmin) return;

    const box = document.createElement('div');
    box.className = 'raja-top-vid-card-box';

    if (vidUrl) {
      box.innerHTML = `
        <video src="${vidUrl}" controls playsinline preload="metadata"></video>
        <div class="px-3 py-2 flex items-center justify-between gap-2 bg-[#0b1326] border-t border-white/10 flex-wrap">
          <span class="text-xs font-bold text-emerald-300"><i class="fa-solid fa-circle-play mr-1"></i>${prodName}</span>
          ${isAdmin ? `
            <div class="flex items-center gap-2">
              <button type="button" onclick="rajaOpenVideoPicker(decodeURIComponent('${encName}'))" class="px-2.5 py-1 rounded-lg bg-cyan-500/20 border border-cyan-400/50 text-cyan-200 text-xs font-bold">Change Video</button>
              <button type="button" onclick="rajaRemoveCardVideo(decodeURIComponent('${encName}'))" class="px-2.5 py-1 rounded-lg bg-rose-500/20 border border-rose-400/50 text-rose-200 text-xs font-bold">Remove</button>
            </div>
          ` : ''}
        </div>
      `;
    } else if (isAdmin) {
      box.innerHTML = `
        <div class="px-3 py-2.5 flex items-center justify-between gap-2 bg-[#0b1326] flex-wrap">
          <span class="text-xs text-gray-200 font-medium"><i class="fa-solid fa-video mr-1.5 text-cyan-400"></i>No video set yet for ${prodName}</span>
          <button type="button" onclick="rajaOpenVideoPicker(decodeURIComponent('${encName}'))" class="px-3 py-1.5 rounded-lg bg-cyan-500/25 border border-cyan-400/50 text-cyan-200 text-xs font-extrabold">Upload Video</button>
        </div>
      `;
    }

    const innerContainer = card.querySelector('.p-4, .p-3, .card-body') || card;
    innerContainer.insertBefore(box, innerContainer.firstChild);
  });
}

async function rajaInitTopVideos() {
  await rajaFetchAllVideos();
  rajaRenderAllCardVideos();
  setTimeout(rajaRenderAllCardVideos, 400);
  setTimeout(rajaRenderAllCardVideos, 1200);
}

window.addEventListener('DOMContentLoaded', rajaInitTopVideos);
window.addEventListener('load', rajaInitTopVideos);

const rajaDomWatcher = new MutationObserver(() => {
  clearTimeout(window._rajaWatchTimer);
  window._rajaWatchTimer = setTimeout(rajaRenderAllCardVideos, 120);
});
rajaDomWatcher.observe(document.documentElement, { childList: true, subtree: true });
</script>
<!-- END_RAJA_VIDEO_UI -->"""

if "</body>" in html:
    html = html.replace("</body>", forced_block + "\n</body>", 1)
else:
    html += "\n" + forced_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Updated forced top video rendering for store cards.")
