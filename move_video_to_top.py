with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# বর্তমান কার্ড স্ট্রাকচারে .product-item এর ভেতরে ${renderProductMediaBlock(grp, idx)} কে একদম ওপরে নেওয়া
old_card = """        return `
          <div class="product-item neon-card neon-border-pink rounded-2xl overflow-hidden" data-name="${grp.name}">
            <div class="p-4">
              <div class="flex items-center justify-between gap-2">
                <h4 class="text-xs sm:text-sm font-extrabold text-white flex items-center gap-1.5 whitespace-nowrap min-w-0">
                  <i class="fa-solid fa-fire text-amber-400 shrink-0"></i> <span class="truncate">${grp.name}</span>
                </h4>
                <span class="text-[10px] bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 px-2 py-0.5 rounded-full font-bold shrink-0">${grp.badge || 'ONLINE'}</span>
              </div>
              <div class="grid grid-cols-2 gap-2 mt-3">
                ${feats.map(f => `<div class="bg-[#0e152b] border border-cyan-500/30 rounded-lg px-2.5 py-1.5 text-xs text-gray-200 flex items-center gap-1.5"><i class="fa-solid fa-bolt text-amber-400"></i> ${f.trim()}</div>`).join('')}
              </div>
              ${renderProductMediaBlock(grp, idx)}"""

new_card = """        return `
          <div class="product-item neon-card neon-border-pink rounded-2xl overflow-hidden" data-name="${grp.name}">
            <div class="p-4">
              <div class="mb-3">${renderProductMediaBlock(grp, idx)}</div>
              <div class="flex items-center justify-between gap-2">
                <h4 class="text-xs sm:text-sm font-extrabold text-white flex items-center gap-1.5 whitespace-nowrap min-w-0">
                  <i class="fa-solid fa-fire text-amber-400 shrink-0"></i> <span class="truncate">${grp.name}</span>
                </h4>
                <span class="text-[10px] bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 px-2 py-0.5 rounded-full font-bold shrink-0">${grp.badge || 'ONLINE'}</span>
              </div>
              <div class="grid grid-cols-2 gap-2 mt-3">
                ${feats.map(f => `<div class="bg-[#0e152b] border border-cyan-500/30 rounded-lg px-2.5 py-1.5 text-xs text-gray-200 flex items-center gap-1.5"><i class="fa-solid fa-bolt text-amber-400"></i> ${f.trim()}</div>`).join('')}
              </div>"""

if old_card in html:
    html = html.replace(old_card, new_card, 1)

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Video block moved to the top of product card.")
