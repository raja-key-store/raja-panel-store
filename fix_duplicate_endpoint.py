with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

target = '@app.route("/api/product_videos", methods=["GET"])\ndef api_get_product_videos():'
if code.count("def api_get_product_videos(") > 1:
    # প্রথমটি রেখে পরবর্তী ডুপ্লিকেট ব্লকগুলো ইউনিক ফাংশন নামে রিনেম করা
    parts = code.split("def api_get_product_videos(")
    rebuilt = parts[0] + "def api_get_product_videos(" + parts[1]
    for idx, part in enumerate(parts[2:], start=2):
        rebuilt += f"def api_get_product_videos_v{idx}(" + part
    code = rebuilt

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Resolved duplicate api_get_product_videos endpoint.")
