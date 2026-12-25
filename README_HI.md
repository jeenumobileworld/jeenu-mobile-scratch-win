# JEENU MOBILE WORLD — Scratch & Win

## Features
- Admin creates one coupon per unique bill of ₹500 or more.
- Prize weights: ₹10 60%, ₹20 25%, ₹50 12%, ₹100 3%.
- Creates a unique customer link and QR code.
- WhatsApp button opens a prefilled message to the entered Indian mobile number. Admin must press Send in WhatsApp.
- Customer can reveal the coupon once; later visits show the same result.
- Admin marks cashback as paid after paying cash in the shop.

## Render deployment
This project needs a Python Web Service (not Static Site). Connect the GitHub repository containing these files.
- Build command: `pip install -r requirements.txt`
- Start command: `python app.py`
- Environment variables: `SECRET_KEY` (long random private value), `ADMIN_USER` (e.g. admin), `ADMIN_PASSWORD_HASH` (Werkzeug password hash).
- Persistent disk is required at `/var/data`; set `DATABASE_PATH=/var/data/jeenu.db`.
- Use a persistent disk/database and test backups before live use.

## Admin setup
Generate a password hash locally with:
`python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR_STRONG_PASSWORD'))"`
Set the output as `ADMIN_PASSWORD_HASH` in Render. Do not share your password or hash in chat.

## Important
This is a starter, not a security-audited production service. Before collecting real customer details, add CSRF protection, rate limiting, OTP verification if needed, privacy notice, secure backup/restore, and review hosting costs/storage. Test with fake coupons first. WhatsApp opens a prefilled message; it does not automatically send it.
