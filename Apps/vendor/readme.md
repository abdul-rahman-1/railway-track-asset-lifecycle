# Vendor App - Flask Application

This is a simple **Flask application** for managing vendor data. The app generates a **unique serial number** for each entry, creates a **QR code**, and stores the details in **MongoDB**.

---

## 🚀 Features

* Generate **unique serial IDs** automatically.
* Create a **QR code** for each vendor record.
* Store data in **MongoDB Atlas**.

---

## 🛠️ Tech Stack

* **Flask** (Python web framework)
* **MongoDB Atlas** (Database)
* **pymongo** (MongoDB driver)
* **python-dotenv** (Environment variables)
* **qrcode** (QR code generator)

---

## 📂 Project Structure

```
vendor-app/
│-- app.py           # Main Flask server
│-- .env             # Environment variables
│-- requirements.txt # Dependencies
│-- README.md        # Documentation
│-- qr_codes/        # Folder where QR codes are saved
```

---

## ⚙️ Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/vendor-app.git
cd vendor-app
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate   # On Linux/Mac
venv\Scripts\activate      # On Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Create `.env` File

```env
MONGO_URI=your-mongo-uri
MONGO_DB=Vendor_db
MONGO_COLLECTION=Vendors
FLASK_SECRET_KEY=change-me
PORT=5000
```

### 5. Run the Server

```bash
python app.py
```

The app will start at: `http://localhost:5000`

---



## 🧾 Requirements

Add this in `requirements.txt`:

```txt
flask
pymongo
python-dotenv
qrcode
pillow
```

---

## 📌 Notes

* Each vendor gets a unique serial like `RTS-YYYYMMDDHHMMSS`.
* A QR code is auto-generated and saved in the `qr_codes/` folder.
* Vendor details + QR path are stored in MongoDB.

