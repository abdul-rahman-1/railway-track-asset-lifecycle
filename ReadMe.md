# 🚂 Railway Track Asset Lifecycle Management

![Railway System Logo](logo.jpeg)

**Smart India Hackathon 2025 | Problem Statement: SIH 25021**

A QR-based asset tracking system for Indian Railways track fittings with end-to-end lifecycle management.

---

## ✨ Key Features

- **Vendor App:** Generate unique IDs and QR codes for new components
- **Railway App:** Track assets from installation through inspections to expiry
- **Real-time Updates:** Installation dates, health status, and inspection records
- **Automatic Warnings:** Expiry and warranty notifications
- **Modern UI:** Bootstrap 5 + Tailwind CSS responsive design

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- MongoDB Atlas account
- Git

### Installation
```bash
# Clone repository
git clone <your-repo-url>
cd railway-track-asset-lifecycle

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r Apps/vendor/requirements.txt
pip install -r Apps/railway/requirements.txt

# Configure environment
cp Apps/vendor/.env.example Apps/vendor/.env
cp Apps/railway/.env.example Apps/railway/.env
# Edit .env files with your MongoDB credentials
```

### Run Applications
```bash
# Terminal 1: Vendor App (http://localhost:5000)
cd Apps/vendor && python app.py

# Terminal 2: Railway App (http://localhost:5001)
cd Apps/railway && python app.py
```

---

## 📖 Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Setup & usage guide
- **[SECURITY.md](SECURITY.md)** - Security policy & credential management
- **[FRONTEND_IMPROVEMENTS.md](FRONTEND_IMPROVEMENTS.md)** - Design system details

---

## 🏗️ Architecture

```
railway-track-asset-lifecycle/
├── Apps/
│   ├── vendor/              # Vendor QR generation app
│   │   ├── app.py
│   │   ├── templates/
│   │   └── static/qrcodes/
│   └── railway/             # Railway inspection app
│       ├── app.py
│       ├── templates/
│       └── static/
├── Backend/                 # Core API
├── SECURITY.md             # 🔐 Read this first!
├── QUICKSTART.md           # Quick setup guide
└── logo.jpeg               # Project logo
```

---

## 🎯 System Workflow

1. **Vendor** enters item type, vendor name, lot number
2. **System** auto-generates unique ID and QR code
3. **Railway Authority** scans QR or searches by ID
4. **Inspector** marks installation and performs inspections
5. **System** tracks health status until expiry (20 years)

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python Flask |
| Database | MongoDB |
| Frontend | HTML5, CSS3, Bootstrap 5, Tailwind CSS |
| QR Generation | Python qrcode library |
| Image Processing | OpenCV, Pillow |

---

## 🔐 Security

- ✅ Environment-based credentials (never hardcoded)
- ✅ `.gitignore` prevents credential leaks
- ✅ `.env.example` templates for safe sharing
- ✅ Input validation on all forms
- ✅ MongoDB authentication required

**⚠️ IMPORTANT:** See [SECURITY.md](SECURITY.md) for credential management and production deployment.

---

## 📊 Database

**Database:** `Railway_db`  
**Collection:** `Railway`

**Fields:**
- `unique_id` - Unique identifier (RTF-xxx-yyy format)
- `type` - Item type (rail_clip, liner, rail_pad, sleeper)
- `DOM` - Date of Manufacture
- `DOI` - Date of Installation
- `expiry_date` - Calculated as 20 years from DOM
- `health` - Status (100%, 80%, 50%, Failed)
- `metadata` - Vendor and lot information

---

## 📱 Responsive Design

All applications are fully responsive:
- ✅ Desktop browsers
- ✅ Tablets
- ✅ Mobile devices

---

## 🤝 Contributing

1. Create a feature branch
2. Make changes locally
3. Test both applications
4. Submit pull request

---

## 📄 License

This project is part of Smart India Hackathon 2025.

---

## 👨‍💻 Team

**Abdul Rahman**  
Smart India Hackathon 2025

---

## 📞 Support

- **Quick Help:** See [QUICKSTART.md](QUICKSTART.md)
- **Security Issues:** See [SECURITY.md](SECURITY.md)
- **Design Details:** See [FRONTEND_IMPROVEMENTS.md](FRONTEND_IMPROVEMENTS.md)

---

**Status:** ✅ Complete & Production-Ready
