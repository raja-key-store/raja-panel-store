with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. প্রোডাক্ট কার্ডের শিরোনাম এক লাইনে রেখে ফন্ট বড় ও স্পষ্ট করা
old_h4 = '<h4 class="text-xs sm:text-sm font-extrabold text-white flex items-center gap-1.5 whitespace-nowrap min-w-0">'
new_h4 = '<h4 class="text-sm sm:text-base font-extrabold text-white flex items-center gap-2 whitespace-nowrap min-w-0">'
if old_h4 in html:
    html = html.replace(old_h4, new_h4, 1)

# 2. ফিচার বক্সের লেখা বড় করা
old_feat = 'class="bg-[#0e152b] border border-cyan-500/30 rounded-lg px-2.5 py-1.5 text-xs text-gray-200 flex items-center gap-1.5"'
new_feat = 'class="bg-[#0e152b] border border-cyan-500/30 rounded-xl px-3 py-2 text-[13px] font-semibold text-gray-100 flex items-center gap-2"'
if old_feat in html:
    html = html.replace(old_feat, new_feat, 1)

# 3. PANEL FILE+SET UP ও VIDEO / FEEDBACK বাটনের লেখা বড় করা
old_btn1 = 'class="py-2.5 px-2 rounded-xl bg-[#091a24] border border-teal-400/50 hover:border-teal-300 text-teal-300 font-extrabold text-[11px] tracking-wide flex items-center justify-center gap-1.5"'
new_btn1 = 'class="py-3 px-2.5 rounded-xl bg-[#091a24] border border-teal-400/50 hover:border-teal-300 text-teal-300 font-extrabold text-xs tracking-wide flex items-center justify-center gap-1.5"'
if old_btn1 in html:
    html = html.replace(old_btn1, new_btn1, 1)

old_btn2 = 'class="py-2.5 px-2 rounded-xl bg-[#1b0918] border border-rose-500/50 hover:border-rose-400 text-rose-300 font-extrabold text-[11px] tracking-wide flex items-center justify-center gap-1.5"'
new_btn2 = 'class="py-3 px-2.5 rounded-xl bg-[#1b0918] border border-rose-500/50 hover:border-rose-400 text-rose-300 font-extrabold text-xs tracking-wide flex items-center justify-center gap-1.5"'
if old_btn2 in html:
    html = html.replace(old_btn2, new_btn2, 1)

# 4. PURCHASE KEY বাটন ও প্ল্যান লিস্টের লেখা বড় করা
html = html.replace(
    'class="w-full mt-3 py-3 rounded-xl btn-gradient text-white font-extrabold text-xs tracking-wider shadow-lg"',
    'class="w-full mt-3 py-3.5 rounded-xl btn-gradient text-white font-extrabold text-sm tracking-wider shadow-lg"'
)
html = html.replace(
    'class="text-xs font-extrabold text-white truncate">${p.plan.toUpperCase()}',
    'class="text-sm font-extrabold text-white truncate">${p.plan.toUpperCase()}'
)

# 5. ভিডিও ব্লকের টেক্সট ও বাটনগুলোও একটু বড় ও স্পষ্ট করা
html = html.replace('text-[11px] text-gray-400', 'text-xs text-gray-200 font-medium')
html = html.replace('text-[10px] font-bold shrink-0">Upload Video', 'text-xs font-extrabold shrink-0">Upload Video')
html = html.replace('text-[10px] font-bold">Change Video', 'text-[11px] font-extrabold">Change Video')
html = html.replace('text-[10px] font-bold">Remove', 'text-[11px] font-extrabold">Remove')

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Card & button font sizes restored to bigger, clearer sizes.")
