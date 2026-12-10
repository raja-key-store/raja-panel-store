with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

start_tag = "<!-- START_RAJA_CLEAN_VIDEO_UI -->"
end_tag = "<!-- END_RAJA_CLEAN_VIDEO_UI -->"
if start_tag in html and end_tag in html:
    s = html.find(start_tag)
    e = html.find(end_tag) + len(end_tag)
    block = html[s:e]

    # একই কার্ডে পুরোনো বা অতিরিক্ত 'No video set yet' / ভিডিও বক্স থাকলে সরিয়ে শুধু একটি রাখবে
    old_cleanup = """  function rajaRenderCards() {
    rajaRenderScheduled = false;
    const cards = rajaFindCards();"""

    new_cleanup = """  function rajaRemoveExtraVideoBoxes(card, keepBox) {
    Array.from(card.children).forEach(ch => {
      if (ch === keepBox) return;
      const txt = (ch.innerText || "").trim();
      const hasVid = ch.tagName === "VIDEO" || (ch.querySelector && ch.querySelector("video"));
      if (hasVid || txt.startsWith("No video set yet") || txt.includes("Upload Video") && txt.includes("No video set yet")) {
        ch.remove();
      }
    });
    card.querySelectorAll("*").forEach(el => {
      if (el === keepBox || keepBox.contains(el) || el.contains(keepBox)) return;
      const t = (el.innerText || "").trim();
      if (t.startsWith("No video set yet") && t.includes("Upload Video") && t.length < 180) {
        el.remove();
      }
    });
  }

  function rajaRenderCards() {
    rajaRenderScheduled = false;
    const cards = rajaFindCards();"""

    if old_cleanup in block:
        block = block.replace(old_cleanup, new_cleanup, 1)

    old_insert = """      if (!box) {
        box = document.createElement("div");
        box.className = "raja-clean-vid-box";
        card.insertBefore(box, card.firstChild);
      }"""

    new_insert = """      if (!box) {
        box = document.createElement("div");
        box.className = "raja-clean-vid-box";
        card.insertBefore(box, card.firstChild);
      }
      rajaRemoveExtraVideoBoxes(card, box);"""

    if old_insert in block:
        block = block.replace(old_insert, new_insert, 1)

    html = html[:s] + block + html[e:]

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Removed duplicate video boxes so only one clean box appears per card.")
