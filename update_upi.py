with open("templates/index.html", "r", encoding="utf-8") as f:
    src = f.read()

target = "const upiUri = payload.upi_uri || payload.qr_string || payload.payment_url ||"
replacement = '''let upiUri = payload.upi_uri || payload.qr_string || payload.payment_url ||
      `upi://pay?pa=raja2580@fam&pn=RAJA%20PANEL%20STORE&am=${encodeURIComponent(amount)}&cu=INR&tn=${encodeURIComponent(orderId)}`;
    upiUri = upiUri.replace(/([?&]pa=)[^&]+/i, "$1raja2580@fam");
    const __raja_dummy ='''

if target in src and "raja2580@fam" not in src:
    src = src.replace(target, replacement, 1)
    with open("templates/index.html", "w", encoding="utf-8") as f:
        f.write(src)
    print("Updated UPI ID to raja2580@fam successfully.")
else:
    print("UPI target not found or already updated.")
