"""
Railway Authority App — Railway Track Asset Lifecycle Management (SIH 25021)
Fixes applied:
  #1  - Role-based authentication (Flask-Login)
  #2  - Server-side health value whitelist validation
  #3  - File upload validation (MIME type, size, Pillow verify)
  #4  - Install idempotency guard (cannot re-install)
  #5  - Inspect guard (must be installed, must not be expired)
  #6  - Removed blocking cv2.VideoCapture; replaced with browser JS QR scanner
  #7  - Expiry date calculated from DOI (not DOM) at installation time
  #8  - Inspection audit log (inspection_log array pushed on each inspect)
  #9  - Health monotonic degradation enforced (cannot improve health)
  #12 - Default port changed to 5001
  #13 - DEBUG read from environment variable
  #15 - warranty_date backward-compatible read (supports old 'warrenty_date' typo)
  #16 - CSRF protection (Flask-WTF)
  #17 - Fixed double date-parse bug in view_record()
"""

import os
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager, UserMixin,
    login_user, logout_user, login_required, current_user
)
from flask_wtf.csrf import CSRFProtect
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
from PIL import Image, UnidentifiedImageError
import bcrypt

# ── Bootstrap ──────────────────────────────────────────────────────────────
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-me-in-production")

csrf = CSRFProtect(app)  # Fix #16 — CSRF on all POST forms

# ── MongoDB ──────────────────────────────────────────────────────────────────
client     = MongoClient(os.getenv("MONGO_URI"))
db         = client[os.getenv("MONGO_DB")]
collection = db[os.getenv("MONGO_COLLECTION")]
users_col  = db["users"]

# ── Constants ─────────────────────────────────────────────────────────────────
MAX_UPLOAD_BYTES  = 5 * 1024 * 1024   # 5 MB
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}

VALID_HEALTH  = ["100%", "80%", "50%", "Failed"]
HEALTH_ORDER  = {"100%": 3, "80%": 2, "50%": 1, "Failed": 0}

ITEM_LIFESPAN = {"rail_clip": 10, "liner": 7, "rail_pad": 7, "sleeper": 20}

# ── Flask-Login ──────────────────────────────────────────────────────────────
login_manager = LoginManager(app)
login_manager.login_view              = "login"
login_manager.login_message           = "Please log in to access the Railway Authority portal."
login_manager.login_message_category  = "warning"


class User(UserMixin):
    def __init__(self, doc):
        self.id       = str(doc["_id"])
        self.username = doc["username"]
        self.role     = doc["role"]
        self.name     = doc.get("name", doc["username"])


@login_manager.user_loader
def load_user(user_id):
    try:
        doc = users_col.find_one({"_id": ObjectId(user_id)})
        return User(doc) if doc else None
    except Exception:
        return None


def railway_required(f):
    """Decorator — restrict route to 'railway_officer' role only."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "railway_officer":
            flash("Access denied. A Railway Officer account is required.", "danger")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Utility helpers ───────────────────────────────────────────────────────────

def parse_date(value):
    """Parse ISO datetime string → aware datetime. Returns None on failure."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def format_date(dt):
    """Format datetime → YYYY-MM-DD string or None."""
    return dt.strftime("%Y-%m-%d") if dt else None


def get_warranty_raw(record: dict):
    """
    Fix #15 — Backward-compatible read of warranty date.
    Supports both 'warranty_date' (new) and 'warrenty_date' (old typo).
    """
    return record.get("warranty_date") or record.get("warrenty_date")


def validate_image_upload(file):
    """
    Fix #3 — Validate uploaded file.
    Returns (is_valid: bool, error_message: str | None).
    Checks: extension whitelist, file size <= 5 MB, actual image via Pillow.
    """
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, (
            f"File extension '{ext}' is not allowed. "
            f"Accepted: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    # Check size without reading entire file into memory
    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    if size > MAX_UPLOAD_BYTES:
        return False, f"File is too large ({size // 1024} KB). Maximum allowed: 5 MB."

    # Verify it is a real image using Pillow
    try:
        img = Image.open(file)
        img.verify()   # raises on corrupt / non-image files
        file.seek(0)   # reset after verify()
    except UnidentifiedImageError:
        return False, "The uploaded file is not a recognisable image."
    except Exception:
        return False, "Could not read the uploaded file. Please try a different image."

    return True, None


def decode_qr_bytes(file_bytes: bytes):
    """
    Fix #6 — QR decoding from uploaded bytes (not camera).
    Uses OpenCV if available, otherwise returns None gracefully.
    """
    try:
        import cv2
        import numpy as np
        arr = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return None
        detector = cv2.QRCodeDetector()
        data, _, _ = detector.detectAndDecode(img)
        return data.strip() if data else None
    except ImportError:
        return None
    except Exception:
        return None


# ── Auth Routes ───────────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user_doc = users_col.find_one({"username": username, "role": "railway_officer"})
        if user_doc and bcrypt.checkpw(password.encode("utf-8"), user_doc["password_hash"]):
            login_user(User(user_doc))
            flash(f"Welcome, {user_doc.get('name', username)}! 🚆", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("home"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ── Main Routes ───────────────────────────────────────────────────────────────

@app.route("/", methods=["GET", "POST"])
@login_required
@railway_required
def home():
    if request.method == "POST":
        unique_id = request.form.get("unique_id", "").strip()

        # QR image upload path
        if "qr_file" in request.files and request.files["qr_file"].filename != "":
            file = request.files["qr_file"]

            # Fix #3 — Server-side file validation
            is_valid, err = validate_image_upload(file)
            if not is_valid:
                flash(f"Upload rejected: {err}", "danger")
                return redirect(url_for("home"))

            file_bytes = file.read()
            decoded = decode_qr_bytes(file_bytes)
            if decoded:
                unique_id = decoded
            else:
                flash(
                    "No QR code could be decoded from the image. "
                    "Try the in-browser camera scanner or enter the ID manually.",
                    "warning",
                )
                return redirect(url_for("home"))

        if unique_id:
            record = collection.find_one({"unique_id": unique_id})
            if record:
                return redirect(url_for("view_record", unique_id=unique_id))
            flash("No record found for this ID.", "danger")

    return render_template("home.html")


@app.route("/view/<unique_id>")
@login_required
@railway_required
def view_record(unique_id):
    record = collection.find_one({"unique_id": unique_id})
    if not record:
        flash("Record not found.", "danger")
        return redirect(url_for("home"))

    # Fix #17 — Parse ALL dates ONCE, then format. No double-parse.
    raw = {}
    for field in [
        "DOM", "DOI",
        "dom_expiry_date", "expiry_date",
        "last_inspection_date", "next_inspection_date",
    ]:
        raw[field] = parse_date(record.get(field))

    # Fix #15 — Backward-compat warranty field
    raw["warranty_date"] = parse_date(get_warranty_raw(record))

    today = datetime.now(timezone.utc)
    record["expired"]      = bool(raw["expiry_date"]     and raw["expiry_date"] < today)
    record["dom_expired"]  = bool(raw["dom_expiry_date"] and raw["dom_expiry_date"] < today)
    record["warranty_over"] = bool(raw["warranty_date"]  and raw["warranty_date"] < today)

    # Format for template display
    for field, dt in raw.items():
        record[field] = format_date(dt)

    # Format inspection log dates
    log = record.get("inspection_log", [])
    for entry in log:
        entry["date"] = format_date(parse_date(entry.get("date"))) or entry.get("date", "–")

    return render_template("view.html", record=record, inspection_log=log)


@app.route("/install/<unique_id>", methods=["POST"])
@login_required
@railway_required
def install(unique_id):
    record = collection.find_one({"unique_id": unique_id})
    if not record:
        flash("Record not found.", "danger")
        return redirect(url_for("home"))

    # Fix #4 — Idempotency guard
    if record.get("DOI"):
        flash(
            "This asset is already marked as installed. "
            "Installation date cannot be overwritten.",
            "warning",
        )
        return redirect(url_for("view_record", unique_id=unique_id))

    today         = datetime.now(timezone.utc)
    next_inspect  = today + timedelta(days=182)  # ~6 months

    # Fix #7 — Expiry calculated from DOI, not DOM
    item_type      = record.get("type", "rail_clip")
    lifespan_years = ITEM_LIFESPAN.get(item_type, 10)
    expiry_from_doi = (today + timedelta(days=lifespan_years * 365)).isoformat()

    collection.update_one(
        {"unique_id": unique_id},
        {
            "$set": {
                "DOI":                  today.isoformat(),
                "expiry_date":          expiry_from_doi,
                "next_inspection_date": next_inspect.isoformat(),
            }
        },
    )
    flash(
        f"✅ Installation recorded by {current_user.name}. "
        f"Asset expiry set to {lifespan_years} years from today. "
        "Next inspection scheduled in 6 months.",
        "success",
    )
    return redirect(url_for("view_record", unique_id=unique_id))


@app.route("/inspect/<unique_id>", methods=["GET", "POST"])
@login_required
@railway_required
def inspect(unique_id):
    record = collection.find_one({"unique_id": unique_id})
    if not record:
        flash("Record not found.", "danger")
        return redirect(url_for("home"))

    # Fix #5 — Must be installed before inspection
    if not record.get("DOI"):
        flash(
            "This asset has not been installed yet. "
            "Mark it as installed before performing an inspection.",
            "warning",
        )
        return redirect(url_for("view_record", unique_id=unique_id))

    # Fix #5 — Cannot inspect expired asset
    expiry_dt = parse_date(record.get("expiry_date"))
    if expiry_dt and expiry_dt < datetime.now(timezone.utc):
        flash(
            "This asset has expired and can no longer be inspected. "
            "Please retire or replace it.",
            "danger",
        )
        return redirect(url_for("view_record", unique_id=unique_id))

    current_health = record.get("health", "100%")

    if request.method == "POST":
        new_health = request.form.get("health", "").strip()

        # Fix #2 — Server-side whitelist
        if new_health not in VALID_HEALTH:
            flash("Invalid health value submitted.", "danger")
            return redirect(url_for("inspect", unique_id=unique_id))

        # Fix #9 — Monotonic degradation: new health must be <= current health
        if HEALTH_ORDER.get(new_health, -1) > HEALTH_ORDER.get(current_health, 0):
            flash(
                f"Health cannot be improved from '{current_health}' to '{new_health}'. "
                "Asset health can only stay the same or degrade over time.",
                "danger",
            )
            return redirect(url_for("inspect", unique_id=unique_id))

        now          = datetime.now(timezone.utc)
        next_inspect = now + timedelta(days=182)

        # Fix #8 — Append to inspection log
        log_entry = {
            "date":            now.isoformat(),
            "health":          new_health,
            "previous_health": current_health,
            "inspector":       current_user.username,
            "inspector_name":  current_user.name,
        }

        collection.update_one(
            {"unique_id": unique_id},
            {
                "$set": {
                    "health":               new_health,
                    "last_inspection_date": now.isoformat(),
                    "next_inspection_date": next_inspect.isoformat(),
                },
                "$push": {"inspection_log": log_entry},
            },
        )
        flash("✅ Inspection recorded successfully. Next due in 6 months.", "success")
        return redirect(url_for("view_record", unique_id=unique_id))

    return render_template(
        "inspect.html",
        record=record,
        valid_health=VALID_HEALTH,
        health_order=HEALTH_ORDER,
        current_health=current_health,
    )


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"  # Fix #13
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5001)), debug=debug)  # Fix #12
