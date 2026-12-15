# AI-Powered Pre-Market NIFTY Prediction System

Production-oriented scaffold for a pre-market NIFTY intelligence platform with:

- FastAPI backend
- Real-time WebSocket updates
- Feature engineering for Indian, global, forex, and commodity markets
- News sentiment aggregation
- Hybrid prediction engine
- React dashboard UI

## What is included

- A modular backend that exposes:
  - `GET /market-data`
  - `GET /news-sentiment`
  - `GET /prediction`
  - `GET /dashboard`
  - `WS /live-stream`
- A premium-style React dashboard with live state, a prediction panel, and news sentiment cards
- Optional hooks for real data providers, transformer sentiment, and PyTorch model loading
- A synthetic fallback data layer so the system works before live vendor keys are wired

## Important note

This repo is a scaffold and working prototype foundation, not a live trading system.
To connect it to production feeds, wire your preferred market/news providers and validate all data licensing, latency, and compliance requirements before use.

## Layout

- `backend/` - FastAPI app, feature engine, sentiment engine, and predictor
- `frontend/` - React + Vite dashboard

## Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL` if your backend is not running on `http://localhost:8000`.

## Environment variables

- `UPDATE_INTERVAL_SECONDS` - websocket refresh cadence, default `30`
- `CORS_ORIGINS` - comma-separated allowlist, default `*`
- `FINBERT_MODEL` - optional Hugging Face model identifier or local path
- `TORCH_MODEL_PATH` - optional PyTorch weights path for the GRU-attention model
- `VITE_API_BASE_URL` - frontend API base URL

## Optional ML install

If you want the PyTorch and transformer pieces available in the backend environment, install:

```bash
pip install -r backend/requirements-ml.txt
```






#backend 
cd "C:\Users\smitp\Desktop\ai-trading-tool\backend"
.\.venv\Scripts\activate
uvicorn app.main:app --reload

#frontend 
cd "C:\Users\smitp\Desktop\ai-trading-tool\frontend"
npm run dev