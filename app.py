import os
from datetime import datetime, timezone
from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from pymongo import MongoClient, ReturnDocument

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
DB_NAME = "whatsapp"
COLLECTION_NAME = "processed_messages"
CORS_ORIGIN = os.getenv("CORS_ORIGIN", "*")  # set to frontend URL in production

client = MongoClient(MONGODB_URI)
db = client[DB_NAME]
col = db[COLLECTION_NAME]

app = FastAPI(title="WhatsApp Web Clone API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[CORS_ORIGIN] if CORS_ORIGIN != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SendMessageIn(BaseModel):
    wa_id: str
    name: Optional[str] = None
    text: str
    timestamp: Optional[int] = None

def now_seconds() -> int:
    return int(datetime.now(timezone.utc).timestamp())

@app.get("/api/health")
def health():
    return {"ok": True}

@app.post("/api/webhook")
def webhook(payload: Dict[str, Any] = Body(...)):
    event_type = payload.get("type") or payload.get("event") or payload.get("object")
    status = payload.get("status") or payload.get("message_status")

    meta_msg_id = payload.get("meta_msg_id") or payload.get("id") or payload.get("message_id")
    wa_id = payload.get("wa_id") or payload.get("from") or payload.get("phone") or "unknown"
    name = payload.get("name") or payload.get("profile", {}).get("name")
    timestamp = payload.get("timestamp")

    if status and meta_msg_id:
        doc = col.find_one_and_update(
            {"meta_msg_id": meta_msg_id},
            {"$set": {"status": status}},
            return_document=ReturnDocument.AFTER,
        )
        return {"updated": bool(doc), "status": status}

    text = None
    if "text" in payload:
        text = payload["text"] if isinstance(payload["text"], str) else payload["text"].get("body")
    elif isinstance(payload.get("message"), dict):
        text = payload["message"].get("text") or payload["message"].get("body")

    if text:
        doc = {
            "wa_id": str(wa_id),
            "name": name or "Unknown",
            "direction": payload.get("direction", "inbound"),  # inbound / outbound
            "meta_msg_id": meta_msg_id or f"local-{now_seconds()}",
            "text": text,
            "timestamp": int(timestamp) if timestamp else now_seconds(),
            "status": payload.get("status") or "sent",
        }
        col.update_one({"meta_msg_id": doc["meta_msg_id"]}, {"$setOnInsert": doc}, upsert=True)
        return {"inserted": True, "id": doc["meta_msg_id"]}

    return {"received": True}

@app.get("/api/chats")
def get_chats():
    pipeline = [
        {"$sort": {"timestamp": -1}},
        {"$group": {
            "_id": "$wa_id",
            "name": {"$first": "$name"},
            "last_message": {"$first": "$text"},
            "last_timestamp": {"$first": "$timestamp"},
            "last_status": {"$first": "$status"},
        }},
        {"$sort": {"last_timestamp": -1}}
    ]
    data = list(col.aggregate(pipeline))
    return [{"wa_id": d["_id"], **{k: v for k, v in d.items() if k != "_id"}} for d in data]

@app.get("/api/messages/{wa_id}")
def get_messages(wa_id: str):
    msgs = list(col.find({"wa_id": wa_id}).sort("timestamp", 1))
    for m in msgs:
        m["_id"] = str(m.get("_id", ""))
    return msgs

@app.post("/api/messages/send")
def send_message(data: SendMessageIn):
    doc = {
        "wa_id": data.wa_id,
        "name": data.name or "You",
        "direction": "outbound",
        "meta_msg_id": f"local-{now_seconds()}",
        "text": data.text,
        "timestamp": data.timestamp or now_seconds(),
        "status": "sent",
    }
    col.insert_one(doc)
    doc["_id"] = str(doc.get("_id", ""))
    return {"ok": True, "message": doc}
