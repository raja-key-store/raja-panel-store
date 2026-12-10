with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. PURCHASE KEY বাটনে togglePlans(idx) যুক্ত করা এবং dyn-plans-${idx} ডিফল্টভাবে hidden রাখা
old_btn = """PURCHASE KEY
              </button>
              <div id="dyn-plans-${idx}" class="mt-3 space-y-2 pt-2 border-t border-purple-500/20">"""

new_btn = """PURCHASE KEY
              </button>
              <div id="dyn-plans-${idx}" class="hidden mt-3 space-y-2 pt-2 border-t border-purple-500/20">"""

if old_btn in html:
    html = html.replace(old_btn, new_btn, 1)

# <button ... PURCHASE KEY এর আগে onclick="togglePlans(${idx})" যোগ করা
import re
pattern = re.compile(r'(<button\b[^>]*?)(>\s*PURCHASE KEY\s*</button>\s*<div id="dyn-plans-\$\{idx\}")', re.DOTALL)
def add_onclick(m):
    tag_open = m.group(1)
    rest = m.group(2)
    if "onclick=" in tag_open:
        tag_open = re.sub(r'onclick="[^"]*"', 'onclick="togglePlans(${idx})"', tag_open)
    else:
        tag_open = tag_open + ' onclick="togglePlans(${idx})"'
    return tag_open + rest

html = pattern.sub(add_onclick, html, count=1)

# 2. togglePlans ফাংশন যুক্ত করা যদি না থাকে
toggle_fn = """
<script>
if (typeof window.togglePlans !== "function") {
  window.togglePlans = function(idx) {
    const el = document.getElementById("dyn-plans-" + idx);
    if (!el) return;
    el.classList.toggle("hidden");
  };
}
</script>
"""
if "window.togglePlans" not in html:
    if "</body>" in html:
        html = html.replace("</body>", toggle_fn + "\n</body>", 1)
    else:
        html = html + toggle_fn

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Plans list now stays hidden initially and opens on PURCHASE KEY click.")
