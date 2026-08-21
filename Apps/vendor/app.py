"""
Vendor App — Railway Track Asset Lifecycle Management (SIH 25021)
Fixes applied:
  #1  - Role-based authentication (Flask-Login)
  #10 - Duplicate record prevention (vendor + lot + type uniqueness)
  #11 - Vendor name & lot number format validation
  #13 - DEBUG read from environment variable
  #15 - warranty_date (correct spelling)
  #16 - CSRF protection (Flask-WTF)
"""

import uuid
import os
import re
from datetime import datetime, timezone, timedelta
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager, UserMixin,
    login_user, logout_user, login_required, current_user
)
from flask_wtf.csrf import CSRFProtect
from pymongo import MongoClient
from bson import ObjectId
import qrcode
from qrcode.image.pil import PilImage
from dotenv import load_dotenv
import bcrypt

# ── Bootstrap ──────────────────────────────────────────────────────────────
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-me-in-production")

csrf = CSRFProtect(app)  # Fix #16 — CSRF protection on all POST forms

# ── MongoDB ─────────────────────────────────────────────────────────────────
MONGO_URI        = os.getenv("MONGO_URI")
MONGO_DB         = os.getenv("MONGO_DB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION")

if not all([MONGO_URI, MONGO_DB, MONGO_COLLECTION]):
    raise ValueError("❌ Missing MongoDB config. Set MONGO_URI, MONGO_DB, MONGO_COLLECTION in .env")

client     = MongoClient(MONGO_URI)
db         = client[MONGO_DB]
collection = db[MONGO_COLLECTION]
users_col  = db["users"]

# ── QR output directory ─────────────────────────────────────────────────────
QR_DIR = os.path.join(app.root_path, "static", "qrcodes")
os.makedirs(QR_DIR, exist_ok=True)

# ── Asset constants ──────────────────────────────────────────────────────────
VALID_TYPES  = ["rail_clip", "liner", "rail_pad", "sleeper"]
ITEM_LIFESPAN = {"rail_clip": 10, "liner": 7, "rail_pad": 7, "sleeper": 20}
ITEM_WARRANTY = {"rail_clip": 5,  "liner": 3, "rail_pad": 3, "sleeper": 10}

# ── Flask-Login ──────────────────────────────────────────────────────────────
login_manager = LoginManager(app)
login_manager.login_view         = "login"
login_manager.login_message      = "Please log in to access the Vendor portal."
login_manager.login_message_category = "warning"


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


def vendor_required(f):
    """Decorator — restrict route to 'vendor' role only."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "vendor":
            flash("Access denied. A Vendor account is required.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Validation helpers ───────────────────────────────────────────────────────

def validate_vendor_name(name: str) -> bool:
    """Letters, numbers, spaces, hyphens, dots. Length 2–100."""
    return bool(re.match(r"^[a-zA-Z0-9 \-\.]{2,100}$", name))


def validate_lot_number(lot: str) -> bool:
    """Alphanumeric, hyphens, underscores. Length 2–50."""
    return bool(re.match(r"^[a-zA-Z0-9\-_]{2,50}$", lot))


def generate_unique_id(prefix: str = "RTF") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}-{uuid.uuid4().hex[:8]}"


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user_doc = users_col.find_one({"username": username, "role": "vendor"})
        if user_doc and bcrypt.checkpw(password.encode("utf-8"), user_doc["password_hash"]):
            login_user(User(user_doc))
            flash(f"Welcome back, {user_doc.get('name', username)}! 👋", "success")
            return redirect(url_for("index"))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("login"))


@app.route("/", methods=["GET"])
@login_required
@vendor_required
def index():
    return render_template("index.html", valid_types=VALID_TYPES)


@app.route("/create", methods=["POST"])
@login_required
@vendor_required
def create():
    item_type = request.form.get("type", "").strip()
    vendor    = request.form.get("vendor", "").strip()
    lot       = request.form.get("lot", "").strip()

    # ── Validate item type ───────────────────────────────────────────────────
    if item_type not in VALID_TYPES:
        flash("Invalid item type selected.", "error")
        return redirect(url_for("index"))

    # ── Fix #11 — Validate vendor name ──────────────────────────────────────
    if not vendor or not validate_vendor_name(vendor):
        flash(
            "Vendor name must be 2–100 characters. "
            "Only letters, numbers, spaces, hyphens, and dots are allowed.",
            "error",
        )
        return redirect(url_for("index"))

    # ── Fix #11 — Validate lot number ────────────────────────────────────────
    if not lot or not validate_lot_number(lot):
        flash(
            "Lot number must be 2–50 characters. "
            "Only letters, numbers, hyphens, and underscores are allowed.",
            "error",
        )
        return redirect(url_for("index"))

    # ── Fix #10 — Prevent duplicate (vendor + lot + type) ───────────────────
    existing = collection.find_one(
        {"metadata.vendor": vendor, "metadata.lot": lot, "type": item_type}
    )
    if existing:
        flash(
            f"⚠️ A record already exists for vendor '{vendor}', "
            f"lot '{lot}', type '{item_type}'. "
            f"Existing Unique ID: {existing['unique_id']}",
            "error",
        )
        return redirect(url_for("index"))

    # ── Build document ───────────────────────────────────────────────────────
    unique_id = generate_unique_id()
    now       = datetime.now(timezone.utc)

    lifespan_years  = ITEM_LIFESPAN.get(item_type, 10)
    warranty_years  = ITEM_WARRANTY.get(item_type, 5)

    dom_expiry_date = (now + timedelta(days=lifespan_years * 365)).isoformat()
    warranty_date   = (now + timedelta(days=warranty_years * 365)).isoformat()  # Fix #15

    doc = {
        "unique_id":          unique_id,
        "type":               item_type,
        "DOM":                now.isoformat(),
        "DOI":                None,
        "dom_expiry_date":    dom_expiry_date,  # reference expiry from manufacture date
        "expiry_date":        None,             # Fix #7: set at installation from DOI
        "warranty_date":      warranty_date,    # Fix #15: correct spelling
        "last_inspection_date": None,
        "health":             "100%",
        "next_inspection_date": None,
        "inspection_log":     [],               # Fix #8: audit trail
        "metadata": {
            "vendor":     vendor,
            "lot":        lot,
            "created_by": current_user.username,
        },
    }

    insert_result = collection.insert_one(doc)
    doc["_id"] = str(insert_result.inserted_id)

    # ── Generate QR ──────────────────────────────────────────────────────────
    img: PilImage = qrcode.make(unique_id)
    qr_path = os.path.join(QR_DIR, f"{unique_id}.png")
    img.save(qr_path)

    return render_template(
        "success.html",
        unique_id=unique_id,
        qr_image=url_for("static", filename=f"qrcodes/{unique_id}.png"),
        doc=doc,
        inserted_id=str(insert_result.inserted_id),
    )


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"  # Fix #13
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=debug)
