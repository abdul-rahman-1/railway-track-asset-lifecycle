"""
seed_users.py — Run once to create default users in MongoDB.

Usage:
    python seed_users.py

This reads your .env from Apps/vendor/.env (or Apps/railway/.env — same DB).
Default credentials created:
    vendor_admin   / vendor123    (role: vendor)
    railway_officer / officer123  (role: railway_officer)

Change passwords immediately after first login in production!
"""

import os
import sys
import bcrypt
from pymongo import MongoClient
from dotenv import load_dotenv

# Load env from vendor app (both apps share same MongoDB)
vendor_env  = os.path.join(os.path.dirname(__file__), "Apps", "vendor", ".env")
railway_env = os.path.join(os.path.dirname(__file__), "Apps", "railway", ".env")

if os.path.exists(vendor_env):
    load_dotenv(vendor_env)
    print(f"📂 Loaded config from: Apps/vendor/.env")
elif os.path.exists(railway_env):
    load_dotenv(railway_env)
    print(f"📂 Loaded config from: Apps/railway/.env")
else:
    print()
    print("❌  No .env file found!")
    print()
    print("   Both Apps/vendor/.env and Apps/railway/.env are missing.")
    print("   Please create one before running this script.")
    print()
    print("   Steps:")
    print("   1. Copy the template:")
    print("      copy Apps\\vendor\\.env.example  Apps\\vendor\\.env")
    print("      copy Apps\\railway\\.env.example Apps\\railway\\.env")
    print()
    print("   2. Open Apps\\vendor\\.env and fill in your MongoDB credentials:")
    print("      MONGO_URI=mongodb+srv://<user>:<pass>@<cluster>.mongodb.net/...")
    print("      MONGO_DB=Railway_db")
    print("      MONGO_COLLECTION=Railway")
    print("      FLASK_SECRET_KEY=some-random-secret")
    print()
    print("   3. Do the same for Apps\\railway\\.env  (change PORT=5001)")
    print()
    print("   4. Then re-run:  python seed_users.py")
    print()
    sys.exit(1)

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB  = os.getenv("MONGO_DB")

if not MONGO_URI or not MONGO_DB:
    print()
    print("❌  MONGO_URI or MONGO_DB is empty in your .env file.")
    print("   Make sure both are set:")
    print("   MONGO_URI=mongodb+srv://...")
    print("   MONGO_DB=Railway_db")
    print()
    sys.exit(1)

client = MongoClient(MONGO_URI)
db     = client[MONGO_DB]
users  = db["users"]

DEFAULT_USERS = [
    {
        "username": "vendor_admin",
        "password": "vendor123",
        "role":     "vendor",
        "name":     "Vendor Administrator",
    },
    {
        "username": "vendor_test",
        "password": "test1234",
        "role":     "vendor",
        "name":     "Test Vendor Account",
    },
    {
        "username": "railway_officer",
        "password": "officer123",
        "role":     "railway_officer",
        "name":     "Railway Authority Officer",
    },
    {
        "username": "railway_test",
        "password": "rail1234",
        "role":     "railway_officer",
        "name":     "Test Railway Officer",
    },
]

print("🔧 Seeding users into MongoDB...")
print(f"   Database: {MONGO_DB}")
print()

for u in DEFAULT_USERS:
    existing = users.find_one({"username": u["username"]})
    if existing:
        print(f"⚠️  User '{u['username']}' already exists — skipping.")
        continue

    hashed = bcrypt.hashpw(u["password"].encode("utf-8"), bcrypt.gensalt())
    users.insert_one({
        "username":      u["username"],
        "password_hash": hashed,
        "role":          u["role"],
        "name":          u["name"],
    })
    print(f"✅ Created: {u['username']}  (role: {u['role']})")

print()
print("━" * 50)
print("Default credentials:")
print("  👷 Vendor Portal   → vendor_admin   / vendor123")
print("  🧪 Vendor Test     → vendor_test    / test1234")
print("  🚆 Railway Portal  → railway_officer / officer123")
print("  🧪 Railway Test    → railway_test   / rail1234")
print("━" * 50)
print("⚠️  Change these passwords before deploying to production!")
