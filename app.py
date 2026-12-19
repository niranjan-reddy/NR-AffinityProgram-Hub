"""Flightfolio desktop application and local data store."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import sys
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from countries import COUNTRIES, PREFERRED_COUNTRIES

APP_NAME = "Flightfolio"
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / APP_NAME
ITERATIONS = 600_000

# A deliberately small directory, not an exhaustive map of operating countries.
# Sources: Air India Maharaja Club FAQ; Emirates Skywards FAQ; Tesco UK Clubcard terms.
PROVIDERS = (
    ("Airlines", "India", "Air India - Maharaja Club"),
    ("Airlines", "United Arab Emirates", "Emirates - Skywards"),
    ("Supermarkets", "United Kingdom", "Tesco - Clubcard"),
)
CATEGORIES = (
    "Airlines", "Clothing", "Cruises", "Entertainment", "Fuel", "Holidays",
    "Hotels", "Restaurants", "Shopping", "Supermarkets", "Travel", "Other",
)


def now():
    return datetime.now(timezone.utc)


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


class AppAPI:
    def __init__(self, data_dir=DATA_DIR):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "flightfolio.db"
        self.token_path = self.data_dir / "session"
        self.user_id = None
        self.lock = threading.RLock()
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE NOT NULL,
                    password BLOB NOT NULL, salt BLOB NOT NULL, name TEXT NOT NULL,
                    email TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL,
                    country TEXT NOT NULL, postal_code TEXT NOT NULL, age INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
                    expires TEXT NOT NULL, FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS cards (
                    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
                    category TEXT NOT NULL, country TEXT NOT NULL, provider TEXT NOT NULL,
                    number TEXT NOT NULL, expiry TEXT NOT NULL DEFAULT '',
                    points INTEGER NOT NULL DEFAULT 0, expiring_points INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.db_path, timeout=10)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def error(message):
        return {"ok": False, "error": message}

    def provider_catalog(self):
        return {"ok": True, "categories": list(CATEGORIES), "countries": list(COUNTRIES),
                "preferred_countries": list(PREFERRED_COUNTRIES), "providers": [
            {"category": category, "country": country, "provider": provider}
            for category, country, provider in PROVIDERS
        ]}

    def _start_session(self, db, user_id):
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        db.execute("DELETE FROM sessions WHERE user_id = ? OR expires <= ?", (user_id, now().isoformat()))
        db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (digest, user_id, (now() + timedelta(days=9)).isoformat()))
        self.token_path.write_text(token, encoding="ascii")
        self.user_id = user_id

    def register(self, payload):
        try:
            username = str(payload.get("username", "")).strip()
            password = str(payload.get("password", ""))
            fields = [str(payload.get(k, "")).strip() for k in ("name", "email", "phone", "address", "country", "postal_code")]
            age = int(payload.get("age", ""))
            if not username or len(username) > 100 or len(password) < 8 or not all(fields) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", fields[1]) or not 1 <= age <= 120:
                return self.error("Complete all fields, enter a valid email and age, and use a password of at least 8 characters.")
            salt = secrets.token_bytes(16)
            with self.lock, self.connect() as db:
                cursor = db.execute("INSERT INTO users (username, password, salt, name, email, phone, address, country, postal_code, age) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (username, password_hash(password, salt), salt, *fields, age))
                self._start_session(db, cursor.lastrowid)
            return {"ok": True, "user": {"username": username, "name": fields[0]}}
        except sqlite3.IntegrityError:
            return self.error("That user ID is already registered.")
        except (ValueError, TypeError, AttributeError):
            return self.error("Please check the registration details.")

    def login(self, payload):
        with self.lock, self.connect() as db:
            user = db.execute("SELECT * FROM users WHERE username = ?", (str(payload.get("username", "")).strip(),)).fetchone()
            password = str(payload.get("password", ""))
            if not user or not hmac.compare_digest(user["password"], password_hash(password, user["salt"])):
                return self.error("Invalid user ID or password.")
            self._start_session(db, user["id"])
            return {"ok": True, "user": {"username": user["username"], "name": user["name"]}}

    def session(self):
        with self.lock, self.connect() as db:
            try:
                token = self.token_path.read_text(encoding="ascii")
            except (OSError, UnicodeError):
                self.user_id = None
                return self.error("Please sign in.")
            digest = hashlib.sha256(token.encode()).hexdigest()
            user = db.execute("SELECT users.id, users.username, users.name FROM sessions JOIN users ON sessions.user_id = users.id WHERE token_hash = ? AND expires > ?", (digest, now().isoformat())).fetchone()
            if not user:
                self.user_id = None
                return self.error("Your session has expired. Please sign in.")
            db.execute("UPDATE sessions SET expires = ? WHERE token_hash = ?", ((now() + timedelta(days=9)).isoformat(), digest))
            self.user_id = user["id"]
            return {"ok": True, "user": {"username": user["username"], "name": user["name"]}}

    def logout(self):
        with self.lock, self.connect() as db:
            try:
                token = self.token_path.read_text(encoding="ascii")
                db.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(token.encode()).hexdigest(),))
                self.token_path.unlink(missing_ok=True)
            except (OSError, UnicodeError):
                pass
            self.user_id = None
        return {"ok": True}

    def list_cards(self):
        with self.lock, self.connect() as db:
            if self.user_id is None:
                return self.error("Please sign in.")
            rows = db.execute("SELECT id, category, country, provider, number, expiry, points, expiring_points FROM cards WHERE user_id = ? ORDER BY category, provider", (self.user_id,)).fetchall()
            return {"ok": True, "cards": [dict(row) for row in rows]}

    def save_card(self, payload):
        with self.lock, self.connect() as db:
            if self.user_id is None:
                return self.error("Please sign in.")
            try:
                values = [str(payload.get(k, "")).strip() for k in ("category", "country", "provider", "number", "expiry")]
                points = int(payload.get("points") or 0)
                expiring = int(payload.get("expiring_points") or 0)
                if not all(values[:4]) or points < 0 or expiring < 0:
                    raise ValueError()
                if values[4]:
                    datetime.strptime(values[4], "%Y-%m-%d")
                card_id = payload.get("id")
                if card_id:
                    result = db.execute("UPDATE cards SET category=?, country=?, provider=?, number=?, expiry=?, points=?, expiring_points=? WHERE id=? AND user_id=?", (*values, points, expiring, int(card_id), self.user_id))
                    if not result.rowcount:
                        return self.error("Card not found.")
                else:
                    db.execute("INSERT INTO cards (category, country, provider, number, expiry, points, expiring_points, user_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (*values, points, expiring, self.user_id))
                return {"ok": True}
            except (ValueError, TypeError, AttributeError, OverflowError):
                return self.error("Please check the card details.")

    def delete_card(self, card_id):
        with self.lock, self.connect() as db:
            if self.user_id is None:
                return self.error("Please sign in.")
            try:
                result = db.execute("DELETE FROM cards WHERE id=? AND user_id=?", (int(card_id), self.user_id))
                return {"ok": True} if result.rowcount else self.error("Card not found.")
            except (ValueError, TypeError, OverflowError):
                return self.error("Card not found.")


def main():
    import webview

    api = AppAPI()
    with api.connect() as db:
        settings = dict(db.execute("SELECT key, value FROM settings").fetchall())
    try:
        width = max(800, int(settings.get("width", 1280)))
        height = max(600, int(settings.get("height", 800)))
    except ValueError:
        width, height = 1280, 800
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    window = webview.create_window(APP_NAME, (base / "static" / "index.html").as_uri(), js_api=api, width=width, height=height, min_size=(800, 600), maximized=settings.get("maximized", "1") == "1")
    state = {"maximized": settings.get("maximized", "1") == "1", "width": width, "height": height}

    def resized(width, height):
        if not state["maximized"]:
            state.update(width=width, height=height)

    def maximized():
        state["maximized"] = True

    def restored():
        state["maximized"] = False

    def save_size():
        with api.connect() as db:
            db.executemany("INSERT OR REPLACE INTO settings VALUES (?, ?)", [("width", str(state["width"])), ("height", str(state["height"])), ("maximized", "1" if state["maximized"] else "0")])

    window.events.resized += resized
    window.events.maximized += maximized
    window.events.restored += restored
    window.events.closing += save_size
    webview.start()


if __name__ == "__main__":
    main()