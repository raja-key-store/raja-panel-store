with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. প্রোডাক্টের নাম থেকে truncate সরিয়ে বড় ও স্পষ্ট রাখা (প্রয়োজনে সুন্দরভাবে র‍্যাপ বা ফিট হবে, ডট ডট আসবে না)
html = html.replace(
    '<h4 class="text-sm sm:text-base font-extrabold text-white flex items-center gap-2 whitespace-nowrap min-w-0">',
    '<h4 class="text-sm sm:text-base font-extrabold text-white flex items-center gap-2 leading-snug">'
)
html = html.replace(
    '<h4 class="text-xs sm:text-sm font-extrabold text-white flex items-center gap-1.5 whitespace-nowrap min-w-0">',
    '<h4 class="text-sm sm:text-base font-extrabold text-white flex items-center gap-2 leading-snug">'
)
html = html.replace(
    '<i class="fa-solid fa-fire text-amber-400 shrink-0"></i> <span class="truncate">${grp.name}</span>',
    '<i class="fa-solid fa-fire text-amber-400 shrink-0"></i> <span>${grp.name}</span>'
)

# 2. ভিডিও বারের লেখা ও বাটন থেকে truncate সরিয়ে বড় করা
html = html.replace(
    '<span class="truncate">No video set yet for ${prodName}</span>',
    '<span class="leading-snug">No video set yet for ${prodName}</span>'
)
html = html.replace(
    '<span class="text-[10px] text-emerald-300 font-bold truncate"><i class="fa-solid fa-circle-play mr-1"></i> ${prodName}</span>',
    '<span class="text-xs text-emerald-300 font-bold leading-snug"><i class="fa-solid fa-circle-play mr-1"></i> ${prodName}</span>'
)

# 3. বাটনগুলোর লেখা এক লাইনে বড় ও পরিষ্কার রাখা
html = html.replace('PANEL FILE+SET UP', '<span class="whitespace-nowrap">PANEL FILE+SET UP</span>')
html = html.replace('VIDEO / FEEDBACK', '<span class="whitespace-nowrap">VIDEO / FEEDBACK</span>')

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Removed ellipsis dots and restored clear, large text.")
