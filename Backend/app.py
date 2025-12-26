import os
from flask import Flask, request, jsonify
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION")
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "default-secret")

app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]
collection = db[MONGO_COLLECTION]

@app.route("/", methods=["GET"])
def home():
    data = list(collection.find({}, {"_id": 0})) 
    return jsonify({"count": len(data), "data": data})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
