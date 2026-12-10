brand = "RAJA KEY STORE"

for path in ["app.py", "templates/index.html"]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    updated = text.replace("RAJA PANEL STORE", brand).replace("RAJA+PANEL+STORE", "RAJA+KEY+STORE")

    if "<title>" in updated and "</title>" in updated:
        start = updated.find("<title>") + len("<title>")
        end = updated.find("</title>", start)
        updated = updated[:start] + brand + updated[end:]

    with open(path, "w", encoding="utf-8") as f:
        f.write(updated)

print("Brand name updated to:", brand)
