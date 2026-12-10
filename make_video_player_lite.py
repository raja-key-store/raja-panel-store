with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

start_tag = "<!-- START_RAJA_PLAYER_FIX -->"
end_tag = "<!-- END_RAJA_PLAYER_FIX -->"
if start_tag in html and end_tag in html:
    s = html.find(start_tag)
    e = html.find(end_tag) + len(end_tag)
    html = html[:s] + html[e:]

lite_block = """<!-- START_RAJA_PLAYER_FIX -->
<style id="raja-lite-video-style">
  video {
    max-width: 100%;
    max-height: 210px;
    background: #070913;
    border-radius: 10px;
    transform: translateZ(0);
  }
</style>
<script>
(function() {
  function rajaLiteTuneVideos() {
    const vids = document.querySelectorAll('video');
    vids.forEach(v => {
      if (v.dataset.rajaLite === '1') return;
      v.dataset.rajaLite = '1';
      v.setAttribute('playsinline', '');
      v.setAttribute('webkit-playsinline', '');
      v.setAttribute('preload', 'none');

      // ইউজার প্লে চাপলেই কেবল লোড ও প্লে হবে, পেজ স্ক্রলে অযথা লোড চাপ নেবে না
      v.addEventListener('play', () => {
        if (!v.dataset.rajaSrcLoaded && v.getAttribute('src')) {
          v.dataset.rajaSrcLoaded = '1';
        }
      }, { passive: true });
    });
  }

  window.addEventListener('DOMContentLoaded', () => {
    setTimeout(rajaLiteTuneVideos, 300);
    setTimeout(rajaLiteTuneVideos, 1200);
  });
})();
</script>
<!-- END_RAJA_PLAYER_FIX -->"""

if "</body>" in html:
    html = html.replace("</body>", lite_block + "\n</body>", 1)
else:
    html += "\n" + lite_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Applied lightweight video settings to reduce mobile scroll/load lag.")
