with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

old_h4 = '<h4 class="text-base font-extrabold text-white flex items-center gap-2">'
new_h4 = '<h4 class="text-xs sm:text-sm font-extrabold text-white flex items-center gap-1.5 whitespace-nowrap min-w-0">'

if old_h4 in html:
    html = html.replace(old_h4, new_h4, 1)

old_title_span = '<i class="fa-solid fa-fire text-amber-400"></i> ${grp.name}'
new_title_span = '<i class="fa-solid fa-fire text-amber-400 shrink-0"></i> <span class="truncate">${grp.name}</span>'

if old_title_span in html:
    html = html.replace(old_title_span, new_title_span, 1)

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Product titles set to stay on a single line.")
