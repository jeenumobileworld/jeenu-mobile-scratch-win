import os, sqlite3, secrets, string, random
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import check_password_hash
import qrcode
from io import BytesIO
import base64

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "CHANGE_THIS_SECRET_BEFORE_DEPLOYING")
DB = os.environ.get("DATABASE_PATH", "jeenu.db")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "")
PRIZES = [(30, 35), (50, 25), (75, 18), (100, 10), (125, 5), (150, 3), (175, 2), (200, 2)]

def db():
    con = sqlite3.connect(DB, timeout=20)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE NOT NULL,
            bill_no TEXT UNIQUE NOT NULL, amount INTEGER NOT NULL, phone TEXT NOT NULL,
            prize INTEGER NOT NULL, created_at TEXT NOT NULL,
            paid INTEGER NOT NULL DEFAULT 0, paid_at TEXT,
            revealed INTEGER NOT NULL DEFAULT 0, revealed_at TEXT
        )""")
        # Upgrade an existing starter database safely.
        cols = {r["name"] for r in con.execute("PRAGMA table_info(coupons)")}
        if "revealed" not in cols:
            con.execute("ALTER TABLE coupons ADD COLUMN revealed INTEGER NOT NULL DEFAULT 0")
        if "revealed_at" not in cols:
            con.execute("ALTER TABLE coupons ADD COLUMN revealed_at TEXT")
        con.execute("""CREATE TABLE IF NOT EXISTS admins (
            username TEXT PRIMARY KEY, password_hash TEXT NOT NULL
        )""")
        if not con.execute("SELECT 1 FROM admins WHERE username=?", (ADMIN_USER,)).fetchone() and ADMIN_PASSWORD_HASH:
            con.execute("INSERT INTO admins VALUES (?,?)", (ADMIN_USER, ADMIN_PASSWORD_HASH))

def choose_prize():
    return random.choices([prize for prize, _ in PRIZES], weights=[weight for _, weight in PRIZES], k=1)[0]

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def qr_data(url):
    img = qrcode.make(url)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db() as con:
            row = con.execute("SELECT password_hash FROM admins WHERE username=?", (username,)).fetchone()
        if row and check_password_hash(row["password_hash"], password):
            session["admin"] = username
            return redirect(url_for("dashboard"))
        flash("गलत यूज़रनेम या पासवर्ड।")
    return render_template("login.html")

@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def dashboard():
    with db() as con:
        rows = con.execute("SELECT * FROM coupons ORDER BY id DESC LIMIT 100").fetchall()
        total = con.execute("SELECT COUNT(*) n FROM coupons").fetchone()["n"]
        paid = con.execute("SELECT COUNT(*) n FROM coupons WHERE paid=1").fetchone()["n"]
        due = con.execute("SELECT COALESCE(SUM(prize),0) n FROM coupons WHERE paid=0 AND revealed=1").fetchone()["n"]
        paid_sum = con.execute("SELECT COALESCE(SUM(prize),0) n FROM coupons WHERE paid=1").fetchone()["n"]
    return render_template("dashboard.html", rows=rows, total=total, paid=paid, due=due, paid_sum=paid_sum)

@app.route("/admin/create", methods=["GET", "POST"])
@admin_required
def create_coupon():
    if request.method == "POST":
        bill = request.form.get("bill_no", "").strip()
        phone = request.form.get("phone", "").strip()
        try:
            amount = int(request.form.get("amount", "0"))
        except ValueError:
            amount = 0
        if not bill or len(phone) != 10 or not phone.isdigit() or amount < 500:
            flash("सही बिल नंबर और 10 अंकों का मोबाइल नंबर भरें। बिल राशि कम से कम ₹500 होनी चाहिए।")
            return redirect(url_for("create_coupon"))
        code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(10))
        prize = choose_prize()
        try:
            with db() as con:
                con.execute("INSERT INTO coupons(code,bill_no,amount,phone,prize,created_at) VALUES(?,?,?,?,?,?)",
                    (code, bill, amount, phone, prize, datetime.now().isoformat(timespec="seconds")))
        except sqlite3.IntegrityError:
            flash("यह बिल नंबर पहले से इस्तेमाल हो चुका है।")
            return redirect(url_for("create_coupon"))
        return redirect(url_for("coupon_created", code=code))
    return render_template("create.html")

@app.route("/admin/created/<code>")
@admin_required
def coupon_created(code):
    with db() as con:
        row = con.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
    if not row:
        abort(404)
    link = request.url_root.rstrip("/") + url_for("scratch", code=code)
    message = f"नमस्ते! JEENU MOBILE WORLD की ओर से आपका Scratch & Win कूपन: {link}"
    whatsapp_link = "https://wa.me/91" + row["phone"] + "?text=" + __import__("urllib.parse").parse.quote(message)
    return render_template("created.html", row=row, qr=qr_data(link), link=link, whatsapp_link=whatsapp_link)

@app.route("/scratch/<code>", methods=["GET", "POST"])
def scratch(code):
    with db() as con:
        row = con.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
        if not row:
            abort(404)
        if request.method == "POST" and not row["revealed"]:
            con.execute("UPDATE coupons SET revealed=1, revealed_at=? WHERE code=? AND revealed=0",
                        (datetime.now().isoformat(timespec="seconds"), code))
            row = con.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
    return render_template("scratch.html", row=row)

@app.route("/admin/paid/<code>", methods=["POST"])
@admin_required
def mark_paid(code):
    with db() as con:
        con.execute("UPDATE coupons SET paid=1, paid_at=? WHERE code=? AND paid=0 AND revealed=1",
                    (datetime.now().isoformat(timespec="seconds"), code))
    flash("नकद भुगतान की स्थिति अपडेट हो गई।")
    return redirect(url_for("dashboard"))

@app.route("/health")
def health():
    return {"status": "ok"}

with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
    
