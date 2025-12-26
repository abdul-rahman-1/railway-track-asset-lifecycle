# Railway API - Flask + MongoDB

This is a simple **Flask API server** for managing and retrieving railway data stored in **MongoDB Atlas**.

---

## 🚀 Features

* Connects to **MongoDB Atlas** using environment variables.
* Provides API endpoints to:

  * ✅ Check API status
  * ✅ Fetch all records at once

---

## 🛠️ Tech Stack

* **Flask** (Python web framework)
* **MongoDB Atlas** (Database)
* **pymongo** (MongoDB driver)
* **python-dotenv** (Environment variables)

---

## 📂 Project Structure

```
railway-api/
│-- app.py           # Main Flask server
│-- .env             # Environment variables
│-- requirements.txt # Dependencies
│-- README.md        # Documentation
```

---

## ⚙️ Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/railway-api.git
cd railway-api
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
MONGO_DB=Railway_db
MONGO_COLLECTION=Railway
FLASK_SECRET_KEY=change-me
PORT=5000
```

### 5. Run the Server

```bash
python app.py
```

The API will start at: `http://localhost:5000`

---

## 🧾 Requirements

Add this in `requirements.txt`:

```txt
flask
pymongo
python-dotenv
```

---

## 📌 Notes

* Ensure MongoDB Atlas cluster is **accessible**.
* Update `.env` file with your own credentials.
* Can be deployed to **Render / Railway / Docker**.

---
