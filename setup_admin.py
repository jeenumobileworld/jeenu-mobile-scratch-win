import os, sqlite3
from werkzeug.security import generate_password_hash
db_path = os.environ.get("DATABASE_PATH", "jeenu.db")
username = os.environ.get("ADMIN_USER", "admin")
password = os.environ.get("NEW_ADMIN_PASSWORD")
if not password:
    raise SystemExit("Set NEW_ADMIN_PASSWORD first.")
con = sqlite3.connect(db_path)
con.execute("CREATE TABLE IF NOT EXISTS admins (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")
con.execute("INSERT OR REPLACE INTO admins VALUES (?,?)", (username, generate_password_hash(password)))
con.commit()
con.close()
print("Admin login created.")
