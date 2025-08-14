import os, json, glob
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGODB_URI)
db = client["whatsapp"]
col = db["processed_messages"]

def upsert_message(d):
    meta_msg_id = d.get("meta_msg_id") or d.get("id") or d.get("message_id")
    if "status" in d and meta_msg_id:
        col.update_one({"meta_msg_id": meta_msg_id}, {"$set": {"status": d["status"]}}, upsert=True)
    else:
        text = d.get("text")
        if isinstance(text, dict):
            text = text.get("body")
        if not text and isinstance(d.get("message"), dict):
            text = d["message"].get("text") or d["message"].get("body")
        if not text:
            return
        doc = {
            "wa_id": str(d.get("wa_id") or d.get("from") or "unknown"),
            "name": d.get("name") or (d.get("profile") or {}).get("name") or "Unknown",
            "direction": d.get("direction", "inbound"),
            "meta_msg_id": meta_msg_id or f"local-{d.get('timestamp', 0)}",
            "text": text,
            "timestamp": int(d.get("timestamp", 0)),
            "status": d.get("status", "sent"),
        }
        col.update_one({"meta_msg_id": doc["meta_msg_id"]}, {"$setOnInsert": doc}, upsert=True)

def main():
    files = glob.glob("sample_payloads/*.json")
    print(f"Found {len(files)} payload files")
    for fp in files:
        with open(fp, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except Exception as e:
                print("skip", fp, e)
                continue
        if isinstance(data, list):
            for item in data:
                upsert_message(item)
        else:
            upsert_message(data)
    print("Done. Document count:", col.count_documents({}))

if __name__ == "__main__":
    main()
