# VETRI TRENDY STUDIO — Website + Backend

## 1. Quick Start (No external packages required)
1. Copy `server.py` and `index.html` into your website folder alongside your images (`logo.jpeg`, `vetri .jpeg`, `frame.png`, `buss.jpg`, etc.).
2. Open a terminal in that folder and run:
   ```bash
   python server.py
   ```
3. Open `http://localhost:8000` in your browser.
   - All reviews and contact/consultation enquiries are automatically saved to `vetri.db` (SQLite).
   - View saved enquiries anytime at `http://localhost:8000/api/enquiries` and reviews at `http://localhost:8000/api/reviews`.

## 2. Optional: Automatic Email Delivery (Gmail SMTP)
To also receive an email at `vetritrendystudio@gmail.com` whenever someone submits the Contact or Consultation form, set your Gmail address and a Gmail App Password before running `server.py`:

**Windows (PowerShell):**
```powershell
$env:SMTP_USER="vetritrendystudio@gmail.com"
$env:SMTP_PASS="your-16-char-app-password"
python server.py
```

**macOS / Linux:**
```bash
export SMTP_USER="vetritrendystudio@gmail.com"
export SMTP_PASS="your-16-char-app-password"
python3 server.py
```
