import re

with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# /static/uploads/videos/<filename> থেকে proper mimetype ও byte-range/send_file নিশ্চিত করা
route_snippet = """
@app.route("/static/uploads/videos/<path:filename>")
def serve_uploaded_product_video(filename):
    import os
    from flask import send_from_directory, abort
    vid_dir = os.path.realpath(os.path.join(app.root_path, "static", "uploads", "videos"))
    safe_name = os.path.basename(filename)
    full_path = os.path.realpath(os.path.join(vid_dir, safe_name))
    if not full_path.startswith(vid_dir + os.sep) or not os.path.isfile(full_path):
        abort(404)
    ext = os.path.splitext(safe_name)[1].lower()
    mime_map = {
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".ogg": "video/ogg",
        ".mov": "video/quicktime",
        ".m4v": "video/mp4",
    }
    mimetype = mime_map.get(ext, "video/mp4")
    return send_from_directory(vid_dir, safe_name, mimetype=mimetype, conditional=True)
"""

if "def serve_uploaded_product_video" not in code:
    anchor = "if __name__"
    code = code.replace(anchor, route_snippet + "\n" + anchor, 1) if anchor in code else code + "\n" + route_snippet

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# <video ...> ট্যাগে playsinline, preload="metadata", controlsList এবং type="video/mp4" নিশ্চিত করা
html = re.sub(
    r'<video\b([^>]*)>',
    lambda m: m.group(0) if 'playsinline' in m.group(1) else f'<video playsinline webkit-playsinline preload="metadata"{m.group(1)}>',
    html
)

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Configured video serving headers/MIME and mobile <video> attributes.")
