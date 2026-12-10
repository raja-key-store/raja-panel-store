with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

start_tag = "<!-- START_RAJA_PLAYER_FIX -->"
end_tag = "<!-- END_RAJA_PLAYER_FIX -->"
if start_tag in html and end_tag in html:
    s = html.find(start_tag)
    e = html.find(end_tag) + len(end_tag)
    html = html[:s] + html[e:]

smooth_block = """<!-- START_RAJA_PLAYER_FIX -->
<script>
(function() {
  function rajaPrepareVideosOnce() {
    const vids = document.querySelectorAll('video');
    vids.forEach(v => {
      if (v.dataset.rajaPrepared === '1') return;
      v.dataset.rajaPrepared = '1';
      v.setAttribute('playsinline', '');
      v.setAttribute('webkit-playsinline', '');
      v.setAttribute('preload', 'metadata');
      const src = v.getAttribute('src') || '';
      if (src && !v.currentSrc) {
        try { v.load(); } catch (e) {}
      }
    });
  }

  window.addEventListener('DOMContentLoaded', () => {
    setTimeout(rajaPrepareVideosOnce, 250);
    setTimeout(rajaPrepareVideosOnce, 900);
  });

  // শুধু নতুন কোনো video এলিমেন্ট যোগ হলে একবারই প্রিপেয়ার করবে, বারবার load() করবে না
  const obs = new MutationObserver((mutations) => {
    for (const m of mutations) {
      for (const node of m.addedNodes) {
        if (node.nodeType === 1 && (node.tagName === 'VIDEO' || (node.querySelector && node.querySelector('video')))) {
          setTimeout(rajaPrepareVideosOnce, 120);
          return;
        }
      }
    }
  });
  obs.observe(document.documentElement, { childList: true, subtree: true });
})();
</script>
<!-- END_RAJA_PLAYER_FIX -->"""

if "</body>" in html:
    html = html.replace("</body>", smooth_block + "\n</body>", 1)
else:
    html += "\n" + smooth_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Removed heavy interval/reload loop so scrolling and playback stay smooth.")
