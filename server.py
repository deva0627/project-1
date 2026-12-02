#!/usr/bin/env python3
"""
VETRI TRENDY STUDIO — Zero-Dependency Python + SQLite + SMTP Backend
Run: python3 server.py  (or: python server.py on Windows)
"""
import json
import os
import smtplib
import sqlite3
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
DB_PATH = os.environ.get("VETRI_DB", "vetri.db")
TO_EMAIL = os.environ.get("VETRI_TO_EMAIL", "vetritrendystudio@gmail.com")
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")

SEED_REVIEWS = [
    ("Pradeep Kumar", 5, "Photo Frames & Printing",
     "I recently bought a photo frame from Vetri Trendy Studio, and I'm very happy with the quality. The frame is well-made, looks elegant, and was reasonably priced. The service was friendly and the product was delivered as promised. I would definitely recommend Vetri Trendy Studio to anyone looking for good-quality photo frames."),
    ("Rahul", 5, "Studio Photography",
     "I had a great experience at Vetri Trendy Studio! The staff were friendly, professional, and made me feel comfortable throughout my visit. They paid close attention to every detail and delivered exactly the look I wanted."),
    ("Gokul", 5, "e-Seva & Certificates",
     "Excellent service and very professional. Vetri E Seva provides quick, reliable, and hassle-free assistance for all government and online services. The staff are polite, knowledgeable, and guide customers through every step with patience. Transparent pricing and timely service make this the best e-seva center. Highly recommended!"),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                rating INTEGER NOT NULL DEFAULT 5,
                service TEXT DEFAULT '',
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS enquiries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT DEFAULT 'contact',
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                whatsapp TEXT DEFAULT '',
                email TEXT DEFAULT '',
                business TEXT DEFAULT '',
                location TEXT DEFAULT '',
                service_type TEXT DEFAULT '',
                message TEXT DEFAULT '',
                email_sent INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        if count == 0:
            now = datetime.now(timezone.utc).isoformat()
            conn.executemany(
                "INSERT INTO reviews (name, rating, service, text, created_at) VALUES (?, ?, ?, ?, ?)",
                [(n, r, svc, txt, now) for n, r, svc, txt in SEED_REVIEWS],
            )
        conn.commit()


def send_email_notification(subject, body_text):
    if not (SMTP_USER and SMTP_PASS):
        return False, "SMTP credentials not configured (saved to SQLite database only)."
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = SMTP_USER
    msg["To"] = TO_EMAIL
    msg.set_content(body_text)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
    return True, "Email sent."


class VetriHandler(SimpleHTTPRequestHandler):
    def _send_json(self, code, payload):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 1_000_000:
            return None
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        if self.path == "/api/reviews":
            with get_conn() as conn:
                rows = conn.execute(
                    "SELECT id, name, rating, service, text, created_at FROM reviews ORDER BY id DESC"
                ).fetchall()
            return self._send_json(200, {"reviews": [dict(r) for r in rows]})
        if self.path == "/api/enquiries":
            with get_conn() as conn:
                rows = conn.execute(
                    "SELECT id, source, name, phone, whatsapp, email, business, location, service_type, message, email_sent, created_at FROM enquiries ORDER BY id DESC"
                ).fetchall()
            return self._send_json(200, {"enquiries": [dict(r) for r in rows]})
        return super().do_GET()

    def do_POST(self):
        try:
            data = self._read_json()
        except Exception:
            return self._send_json(400, {"error": "Invalid JSON body."})
        if not isinstance(data, dict):
            return self._send_json(400, {"error": "JSON object required."})

        now = datetime.now(timezone.utc).isoformat()

        if self.path == "/api/reviews":
            name = str(data.get("name", "")).strip()
            text = str(data.get("text", "")).strip()
            service = str(data.get("service", "")).strip()
            try:
                rating = max(1, min(5, int(data.get("rating", 5))))
            except Exception:
                rating = 5
            if not name or not text:
                return self._send_json(400, {"error": "Name and review text are required."})
            with get_conn() as conn:
                cur = conn.execute(
                    "INSERT INTO reviews (name, rating, service, text, created_at) VALUES (?, ?, ?, ?, ?)",
                    (name, rating, service, text, now),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT id, name, rating, service, text, created_at FROM reviews WHERE id = ?",
                    (cur.lastrowid,),
                ).fetchone()
            return self._send_json(201, {"review": dict(row)})

        if self.path == "/api/enquiries":
            name = str(data.get("name", "")).strip()
            phone = str(data.get("phone", "")).strip()
            if not name or not phone:
                return self._send_json(400, {"error": "Name and phone are required."})
            source = str(data.get("source", "contact")).strip()
            whatsapp = str(data.get("whatsapp", "")).strip()
            email = str(data.get("email", "")).strip()
            business = str(data.get("business", "")).strip()
            location = str(data.get("location", "")).strip()
            service_type = str(data.get("type", "")).strip()
            message = str(data.get("message", "")).strip()

            body_lines = [
                f"New {source} from VETRI TRENDY STUDIO website",
                f"Name: {name}",
                f"Phone: {phone}",
                f"WhatsApp: {whatsapp}",
                f"Email: {email}",
                f"Business: {business}",
                f"Location: {location}",
                f"Service Type: {service_type}",
                f"Message: {message}",
                f"Submitted: {now}",
            ]
            email_sent = False
            email_note = ""
            try:
                email_sent, email_note = send_email_notification(
                    f"New {source.title()} - {name} ({phone})",
                    "\n".join(body_lines),
                )
            except Exception as exc:
                email_note = f"Saved to database; email failed: {exc}"

            with get_conn() as conn:
                cur = conn.execute(
                    """INSERT INTO enquiries
                       (source, name, phone, whatsapp, email, business, location, service_type, message, email_sent, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (source, name, phone, whatsapp, email, business, location, service_type, message, int(email_sent), now),
                )
                conn.commit()
            return self._send_json(201, {"id": cur.lastrowid, "email_sent": email_sent, "note": email_note})

        return self._send_json(404, {"error": "Not found."})


if __name__ == "__main__":
    init_db()
    print(f"VETRI TRENDY STUDIO server running at http://localhost:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), VetriHandler).serve_forever()
