with open("templates/index.html.bak", "r", encoding="utf-8") as f:
    src = f.read()

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Restored clean layout from index.html.bak")
