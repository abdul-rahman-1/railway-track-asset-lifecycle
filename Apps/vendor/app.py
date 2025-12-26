import uuid
import os
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash
from pymongo import MongoClient
import qrcode
from qrcode.image.pil import PilImage
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")  # fallback only if missing

# MongoDB configuration (only from .env)
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION")

if not all([MONGO_URI, MONGO_DB, MONGO_COLLECTION]):
    raise ValueError("❌ Missing MongoDB configuration. Please set MONGO_URI, MONGO_DB, and MONGO_COLLECTION in .env")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]
collection = db[MONGO_COLLECTION]

# Ensure qrcode output directory exists
QR_DIR = os.path.join(app.root_path, "static", "qrcodes")
os.makedirs(QR_DIR, exist_ok=True)

VALID_TYPES = ["rail_clip", "liner", "rail_pad", "sleeper"]

# Lifespan mapping in years
ITEM_LIFESPAN = {
    "rail_clip": 10,
    "liner": 7,
    "rail_pad": 7,
    "sleeper": 20
}
ITEM_WARRANTY = {
    "rail_clip": 5,
    "liner": 3,
    "rail_pad": 3,
    "sleeper": 10
}

def generate_unique_id(prefix="RTF"):
    # RTF = Railway Track Fitting
    return f"{prefix}-{uuid.uuid4().hex[:8]}-{uuid.uuid4().hex[:8]}"

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", valid_types=VALID_TYPES)

@app.route("/create", methods=["POST"])
def create():
    item_type = request.form.get("type", "").strip()
    vendor = request.form.get("vendor", "").strip()
    lot = request.form.get("lot", "").strip()

    # Basic validations
    if item_type not in VALID_TYPES:
        flash("Invalid item type selected.", "error")
        return redirect(url_for("index"))
    if not vendor:
        flash("Vendor is required.", "error")
        return redirect(url_for("index"))
    if not lot:
        flash("Lot is required.", "error")
        return redirect(url_for("index"))

    # Step 1: Generate unique ID
    unique_id = generate_unique_id()

    # Step 2: Build JSON structure
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    # Calculate expiry date
    lifespan_years = ITEM_LIFESPAN.get(item_type, 10)
    expiry_date = (now + timedelta(days=lifespan_years * 365)).isoformat()
    lifewarrenty_years = ITEM_WARRANTY.get(item_type, 10)
    warrenty_date = (now + timedelta(days=lifewarrenty_years * 365)).isoformat()

    doc = {
        "unique_id": unique_id,
        "type": item_type,
        "DOM": now_iso,                 # Date of Manufacture
        "DOI": None,                    # Date of Installation
        "expiry_date": expiry_date,     # Expiry date
        "warrenty_date": warrenty_date,     # Expiry date
        "last_inspection_date": None,
        "health": "100%",               # Always 100% on generation
        "next_inspection_date": None,
        "metadata": {
            "vendor": vendor,
            "lot": lot
        }
    }

    # Step 3: Insert into MongoDB
    insert_result = collection.insert_one(doc)
    doc["_id"] = str(insert_result.inserted_id)

    # Step 4: Generate QR code with unique_id
    img: PilImage = qrcode.make(unique_id)
    qr_path = os.path.join(QR_DIR, f"{unique_id}.png")
    img.save(qr_path)

    # Success page
    return render_template(
        "success.html",
        unique_id=unique_id,
        qr_image=url_for("static", filename=f"qrcodes/{unique_id}.png"),
        doc=doc,
        inserted_id=str(insert_result.inserted_id)
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
