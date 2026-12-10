GOOGLE_CLIENT_ID = "YOUR_OWN_GOOGLE_CLIENT_ID.apps.googleusercontent.com"

with open("templates/index.html.bak", "r", encoding="utf-8") as f:
    src = f.read()

widget = f'''
<style>
  html, body {{
    width: 100% !important;
    max-width: 100% !important;
    overflow-x: hidden !important;
  }}
  .gsi-bottom-wrap {{
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    padding: 12px 16px 24px 16px !important;
    display: flex !important;
    justify-content: center !important;
    align-items: center !important;
    clear: both !important;
  }}
  .gsi-bottom-wrap iframe {{
    max-width: 100% !important;
  }}
</style>
<script src="https://accounts.google.com/gsi/client" async defer></script>
<div class="gsi-bottom-wrap">
  <div>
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
  </div>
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

if "</body>" in src:
    src = src.replace("</body>", widget + "\n</body>", 1)
else:
    src = src + "\n" + widget

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(src)

print("Updated index.html with responsive bottom Google button.")
