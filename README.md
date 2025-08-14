# WhatsApp Web Clone — FastAPI + React (MongoDB)

End-to-end solution for the evaluation task.

## What you get
- **FastAPI backend** with MongoDB Atlas (`whatsapp.processed_messages`)
- **React (Vite) frontend** styled like WhatsApp Web
- Seed script to process webhook payloads
- Deployment guide for Render (backend) + Vercel (frontend)

---

## Quick Start

### 1) MongoDB Atlas
Create a free cluster and get a connection string, e.g.:

```
mongodb+srv://<user>:<pass>@<cluster>/whatsapp?retryWrites=true&w=majority
```

### 2) Backend
```
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # then edit with your MONGODB_URI and CORS_ORIGIN
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### 3) Seed Payloads (optional)
Drop JSON files into `backend/sample_payloads/` and run:
```
python seed_payloads.py
```

### 4) Frontend
```
cd ../frontend
npm install
npm run dev
```

Open http://localhost:5173

### 5) Deployment
- **Backend (Render)**
  - Build: `pip install -r backend/requirements.txt`
  - Start: `cd backend && uvicorn app:app --host 0.0.0.0 --port $PORT`
  - Env: `MONGODB_URI`, `CORS_ORIGIN`

- **Frontend (Vercel)**
  - Env: `VITE_API_BASE` = your backend URL
  - Deploy

### Submission
- **Working Link / URL to Completed Page** → Vercel URL (frontend)
- **GitHub Repo Link** → Your GitHub repository URL
