GOOGLE_CLIENT_ID = "YOUR_OWN_GOOGLE_CLIENT_ID.apps.googleusercontent.com"

with open("templates/index.html.bak", "r", encoding="utf-8") as f:
    html_src = f.read()

clean_block = f'''
<style>
  html, body {{
    max-width: 100vw !important;
    overflow-x: hidden !important;
  }}
  .raja-google-box {{
    width: 100%;
    max-width: 360px;
    margin: 12px auto 4px auto;
    display: flex;
    justify-content: center;
  }}
</style>
<script src="https://accounts.google.com/gsi/client" async defer></script>
<div class="raja-google-box">
  <div id="g_id_onload"
       data-client_id="{GOOGLE_CLIENT_ID}"
       data-callback="handleGoogleCredential"
       data-auto_prompt="false">
  </div>
  <div class="g_id_signin"
       data-type="standard"
       data-theme="filled_black"
       data-size="large"
       data-width="320"
       data-text="continue_with">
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

if "</body>" in html_src:
    html_src = html_src.replace("</body>", clean_block + "\n</body>", 1)
else:
    html_src = html_src + "\n" + clean_block

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html_src)

print("Fixed Google button layout cleanly.")
