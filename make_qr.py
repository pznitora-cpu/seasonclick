import os, qrcode
url=os.environ.get("PUBLIC_URL")
if not url:
    raise SystemExit("Set PUBLIC_URL to your deployed HTTPS URL first.")
qrcode.make(url).save("four_seasons_qr.png")
print("Saved four_seasons_qr.png for", url)
