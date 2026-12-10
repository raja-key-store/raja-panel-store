# Raja Panel Store

## Update notes
- Product video upload, replace, delete, and legacy video-setting endpoints now require a logged-in Admin session.
- Removed the visible/default Admin PIN from the login form. Enter the PIN configured on the server.
- Existing product plans, user data, database schema, and visual design are retained.

## Important deployment notes
1. Back up your current project folder and `store.db` before replacing files.
2. Keep your existing private `.env` file on the server. Do not publish or share it.
3. Do not replace the existing `store.db` with a blank database; it contains your current users, balances, products, and orders.
4. Ensure `.env` contains a strong `SECRET_KEY` and a private `ADMIN_PIN`.
5. Restart the Flask application after updating the files.

This update is a security/maintenance pass, not a claim that every website setting (branding, payment provider configuration, banners, etc.) has already been converted into editable Admin controls.
