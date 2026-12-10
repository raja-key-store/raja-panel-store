import requests as http_requests

GOOGLE_CLIENT_ID = "YOUR_OWN_GOOGLE_CLIENT_ID.apps.googleusercontent.com"

app_route_code = '''
@app.route("/api/auth/google", methods=["POST"])
def api_auth_google():
    data = request.get_json(silent=True) or {}
    credential = (data.get("credential") or "").strip()
    if not credential:
        return jsonify({"ok": False, "error": "Missing Google credential"}), 400
    try:
        resp = http_requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": credential},
            timeout=10,
        )
        if resp.status_code != 200:
            return jsonify({"ok": False, "error": "Invalid Google token"}), 401
        info = resp.json()
        if info.get("aud") != GOOGLE_CLIENT_ID:
            return jsonify({"ok": False, "error": "Client ID mismatch"}), 401
        email = (info.get("email") or "").strip().lower()
        name = (info.get("name") or email.split("@")[0] or "GoogleUser").strip()
        if not email:
            return jsonify({"ok": False, "error": "Email missing in Google token"}), 400
        return jsonify({"ok": True, "email": email, "name": name})
    except Exception:
        return jsonify({"ok": False, "error": "Google login verification failed"}), 500
'''

with open("app.py", "r", encoding="utf-8") as f:
    app_src = f.read()

if "/api/auth/google" not in app_src:
    if "import requests as http_requests" not in app_src:
        app_src = "import requests as http_requests\n" + app_src
    app_src = app_src + "\n" + app_route_code
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(app_src)

html_widget = f'''
<script src="https://accounts.google.com/gsi/client" async defer></script>
<div id="g_id_onload"
     data-client_id="{GOOGLE_CLIENT_ID}"
     data-callback="handleGoogleCredential"
     data-auto_prompt="false">
</div>
<div class="g_id_signin"
     data-type="standard"
     data-theme="filled_black"
     data-size="large"
     data-text="continue_with">
</div>
<script>
async function handleGoogleCredential(response) {{
  if (!response || !response.credential) return;
  const res = await fetch('/api/auth/google', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ credential: response.credential }})
  }});
  const data = await res.json();
  if (data.ok) {{
    window.location.reload();
  }} else {{
    alert(data.error || 'Google Sign-In failed');
  }}
}}
</script>
'''

with open("templates/index.html", "r", encoding="utf-8") as f:
    html_src = f.read()

if "handleGoogleCredential" not in html_src:
    if "</body>" in html_src:
        html_src = html_src.replace("</body>", html_widget + "\n</body>", 1)
    else:
        html_src = html_src + "\n" + html_widget
    with open("templates/index.html", "w", encoding="utf-8") as f:
        f.write(html_src)

print("Updated app.py and templates/index.html successfully.")
