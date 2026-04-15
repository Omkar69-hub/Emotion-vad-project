# ============================================================
# 🧠 VoxMind AI — Multimodal Emotion-Aware AI Assistant
# ============================================================
# Final-year project | Production-grade SaaS | Interview-ready
# ============================================================

<div align="center">

<img src="https://img.shields.io/badge/VoxMind-AI-6366f1?style=for-the-badge&logo=brain&logoColor=white" />
<br/>

[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19-61dafb?style=flat-square&logo=react)](https://react.dev)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991?style=flat-square&logo=openai)](https://openai.com)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47a248?style=flat-square&logo=mongodb)](https://mongodb.com)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ed?style=flat-square&logo=docker)](https://docker.com)
[![Tests](https://img.shields.io/badge/Tests-79%2F79%20passing-22c55e?style=flat-square&logo=pytest)](./tests)
[![License](https://img.shields.io/badge/License-MIT-f59e0b?style=flat-square)](LICENSE)

**A production-ready, containerized AI SaaS that detects emotions from voice and text using ML + LLM reasoning — backed by a full-stack web platform with analytics, TTS, PDF export, and multilingual support.**

[🚀 Quick Start](#-quick-start) • [📡 API Reference](#-api-reference) • [🐳 Docker Deploy](#-docker-deployment) • [☁️ Cloud Deploy](#-cloud-deployment) • [🧪 Tests](#-running-tests) • [🎬 Demo](#-demo-mode)

</div>

---

## ✨ What It Does

| Feature | Tech | Details |
|---|---|---|
| 🎤 **Voice Emotion Detection** | Random Forest + MFCC | Upload WAV or record mic → ML pipeline detects 7 emotions |
| 💬 **Text Emotion Analysis** | GPT-4o-mini | Semantic LLM analysis with confidence + probability distribution |
| 🌐 **Multilingual Support** | langdetect + deep-translator | Auto-detect language → analyze in English → respond in original |
| 🤖 **AI Chatbot** | GPT-4o-mini | Emotion-aware empathetic multi-turn conversation |
| 🎙️ **Whisper Transcription** | OpenAI Whisper-1 | Voice → text for contextual understanding (runs concurrently with ML) |
| 🔊 **Text-to-Speech** | OpenAI TTS | AI responses read aloud in 6 voices |
| 🧠 **AI Copilot** | Pattern analysis | Proactive insights: alerts, trend analysis, personalized recommendations |
| 📊 **Analytics Dashboard** | Recharts | Emotion trends, sentiment chart, wellness score, pie distribution |
| 📝 **History** | MongoDB | Full log of all sessions with LLM insights, filterable + paginated |
| 👤 **Profile & PDF Export** | fpdf2 | Emotion report download with wellness bar, table, copilot section |
| 🔐 **JWT Auth** | bcrypt + python-jose | Secure signup/login, 7-day tokens, optional user sessions |
| 📈 **Monitoring** | Custom middleware | Request ID tracing, structured access logs, `/api/analytics` endpoint |
| 🐳 **Docker Ready** | docker-compose | One-command full-stack deployment |
| 🚦 **Rate Limiting** | In-memory | 60 req/min/IP, 10/min for auth endpoints |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       React SPA (Vite)                          │
│  AuthPage │ ChatPage │ DashboardPage │ HistoryPage │ ProfilePage │
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTPS / JWT Bearer
┌────────────────────────▼────────────────────────────────────────┐
│              FastAPI Backend (uvicorn, async)                    │
│                                                                  │
│  Middlewares: RequestID → Logging → Security Headers → GZip     │
│  Rate Limiter (60/min) → JWT Guard → Input Sanitization         │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌────────────┐  ┌─────────────┐  │
│  │ML Predict│  │LLM Svc   │  │Copilot Svc │  │Report Svc   │  │
│  │(RF+MFCC) │  │(GPT+TTS) │  │(Patterns)  │  │(fpdf2 PDF)  │  │
│  └────┬─────┘  └────┬─────┘  └────────────┘  └─────────────┘  │
│       │             │                                            │
│  ┌────┴─────────────▼────────────────────────────────────────┐  │
│  │               MongoDB (motor async driver)                 │  │
│  │  users │ emotion_logs │ chat_sessions                      │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
               ┌──────────────▼──────────────┐
               │         OpenAI API           │
               │  GPT-4o-mini │ Whisper-1 │ TTS│
               └─────────────────────────────┘
```

### ML Pipeline
```
WAV File
  → Resample (16kHz) → Normalize amplitude
  → Voice Activity Detection (WebRTC VAD)
  → Feature Extraction (264 dims):
      MFCC (40×3=120) + Spectral (30) + ZCR (1) + RMS (1) + Chroma (12)
  → Random Forest (200 trees, balanced classes)
  → {emotion, confidence, all_probs[7]}
```

---

## 📁 Project Structure

```
emotion-vad-project/
├── backend/                    ← FastAPI REST API
│   ├── main.py                 ← 16 API routes + WebSocket
│   ├── auth.py                 ← JWT + bcrypt
│   ├── models.py               ← Pydantic v2 schemas
│   ├── database.py             ← Async MongoDB (motor)
│   ├── llm_service.py          ← GPT-4o-mini + Whisper + TTS + LRU cache
│   ├── copilot_service.py      ← Pattern analysis, alerts, recommendations
│   ├── report_service.py       ← PDF generator (fpdf2)
│   ├── middleware.py           ← Request ID, logging, analytics
│   ├── prediction_service.py   ← ML inference wrapper
│   ├── seed_demo.py            ← Demo data seeder (30 days)
│   └── requirements.txt
├── src/                        ← Python ML Pipeline
│   ├── features.py             ← MFCC, ZCR, RMS, Spectral, Chroma
│   ├── preprocess.py           ← Audio normalization + resampling
│   ├── vad.py                  ← Voice Activity Detection
│   ├── train.py                ← Model training (Random Forest)
│   ├── predict.py              ← EmotionPredictor class
│   ├── wav2vec2_features.py    ← Deep feature extraction
│   └── dataset_download.py     ← RAVDESS/TESS/CREMA-D downloader
├── frontend/                   ← React + Vite SPA
│   ├── src/
│   │   ├── pages/
│   │   │   ├── AuthPage.jsx
│   │   │   ├── ChatPage.jsx    ← Voice + Text + TTS playback
│   │   │   ├── DashboardPage.jsx ← Recharts + AI Copilot
│   │   │   ├── HistoryPage.jsx
│   │   │   └── ProfilePage.jsx ← Stats + PDF export
│   │   ├── components/
│   │   │   ├── CopilotWidget.jsx   ← Proactive AI insights
│   │   │   └── OnboardingModal.jsx ← First-time walkthrough
│   │   ├── context/
│   │   │   ├── AuthContext.jsx
│   │   │   └── ThemeContext.jsx    ← Dark / Light mode
│   │   ├── App.jsx
│   │   └── index.css              ← Design system (CSS vars)
│   └── vercel.json
├── tests/
│   ├── conftest.py             ← Session-scoped DB mock fixtures
│   └── test_api.py             ← 79 tests across 12 classes
├── docs/
│   ├── ARCHITECTURE.md         ← Full system + data flow diagrams
│   └── DEMO_SCRIPT.md          ← 12-min presentation guide
├── Dockerfile.backend
├── Dockerfile.frontend
├── docker-compose.yml
├── render.yaml                 ← Render.com deployment
├── .github/workflows/
│   └── deploy.yml              ← CI/CD: test → build → deploy
└── .env.example
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- MongoDB running locally **or** MongoDB Atlas URI
- OpenAI API Key ([get one here](https://platform.openai.com/api-keys))

### 1. Clone & Configure

```bash
git clone https://github.com/yourusername/emotion-vad-project.git
cd emotion-vad-project

# Copy and fill in your secrets
cp .env.example .env
```

Edit `.env`:
```env
OPENAI_API_KEY=sk-your-key-here
MONGO_URI=mongodb://localhost:27017
JWT_SECRET=your-32-char-minimum-secret-key
DB_NAME=emotion_assistant
```

### 2. Train the ML Model (first time only)

```bash
pip install -r requirements.txt

# Download datasets (RAVDESS + TESS + CREMA-D)
python -m src.dataset_download

# Train Random Forest classifier
python -m src.train
```

> ⏱️ Training takes ~5–10 minutes. Model saved to `models/emotion_model.pkl`

### 3. Start the Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

🔗 API Docs: <http://localhost:8000/api/docs>

### 4. Start the Frontend

```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```

🔗 App: <http://localhost:5173>

### 5. Seed Demo Data (optional but recommended)

```bash
cd backend
python seed_demo.py
```

> Creates `demo@voxmind.ai` / `Demo@12345` with 90 realistic emotion sessions across 30 days.

---

## 🐳 Docker Deployment

One command to run the complete stack (MongoDB + Backend + Frontend):

```bash
cp .env.example .env     # fill in OPENAI_API_KEY
docker-compose up --build -d

# Check status
docker-compose ps
docker-compose logs -f backend
```

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/api/docs |
| MongoDB | localhost:27017 |

---

## ☁️ Cloud Deployment

### Option A — Render (Backend) + Vercel (Frontend) [Recommended]

**Backend → Render:**
1. Connect GitHub repo to [render.com](https://render.com)
2. Render auto-detects `render.yaml`
3. Set secrets in Render dashboard: `OPENAI_API_KEY`, `MONGO_URI`

**Frontend → Vercel:**
```bash
cd frontend
npx vercel --prod
# Set: VITE_API_URL=https://your-backend.onrender.com
```

### Option B — Railway

```bash
railway init && railway up
# Set env vars in Railway dashboard
```

### Database — MongoDB Atlas

1. Create free cluster at [cloud.mongodb.com](https://cloud.mongodb.com)
2. Connection string: `mongodb+srv://user:pass@cluster.mongodb.net/emotion_assistant`
3. Whitelist `0.0.0.0/0` for cloud deployment

---

## 📡 API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | — | System health, version, features |
| `GET` | `/api/analytics` | — | Request metrics, response times |
| `POST` | `/api/auth/signup` | — | Register → get JWT token |
| `POST` | `/api/auth/login` | — | Login → get JWT token |
| `GET` | `/api/auth/me` | ✅ JWT | Current user profile |
| `POST` | `/api/predict` | Optional | Voice WAV → emotion + LLM insights |
| `POST` | `/api/text-predict` | Optional | Text → emotion (multilingual) |
| `POST` | `/api/chat` | Optional | Emotion-aware AI chatbot |
| `GET` | `/api/history` | Optional | Paginated emotion log |
| `GET` | `/api/dashboard` | Optional | Analytics, trends, wellness |
| `GET` | `/api/copilot` | Optional | AI proactive insight + alert |
| `GET` | `/api/insights` | Optional | Weekly/daily summary |
| `GET` | `/api/profile` | ✅ JWT | User stats + trend + alert |
| `POST` | `/api/tts` | Optional | Text → MP3 audio (OpenAI TTS) |
| `GET` | `/api/report/export` | ✅ JWT | Download PDF emotion report |
| `WS` | `/ws/realtime` | — | Real-time WebSocket text analysis |

### Quick Examples

```bash
# Health check
curl http://localhost:8000/api/health

# Signup
curl -X POST http://localhost:8000/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"Secure123","name":"Your Name"}'

# Text emotion analysis
curl -X POST http://localhost:8000/api/text-predict \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"text":"I feel really anxious about the presentation tomorrow"}'

# Voice emotion analysis
curl -X POST http://localhost:8000/api/predict \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@recording.wav"

# AI Copilot insights
curl http://localhost:8000/api/copilot \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Export PDF report
curl http://localhost:8000/api/report/export \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -o emotion_report.pdf
```

---

## 🧪 Running Tests

```bash
# Install test deps (already in requirements.txt)
pip install pytest pytest-asyncio httpx

# Run full suite
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=backend --cov-report=html

# Run specific class
pytest tests/test_api.py::TestAuth -v
pytest tests/test_api.py::TestCopilotService -v
```

**Current status: ✅ 79/79 passing** (across 12 test classes, no database required)

Test coverage:
- Auth flows (signup, login, JWT guard)
- All 16 API endpoints
- Edge cases (empty text, wrong file type, XSS, oversized input)
- Service unit tests (copilot patterns, wellness score, PDF bytes)

---

## 🎬 Demo Mode

```bash
# Seed 30 days of realistic emotion data + demo account
cd backend
python seed_demo.py

# Optional: reset and re-seed
python seed_demo.py --reset --days 30
```

**Demo credentials:** `demo@voxmind.ai` / `Demo@12345`

> The seeder creates 90 sessions with realistic emotion progressions (stress → improvement → positivity cycles), matching voice/text distribution, and accurate probability distributions.

See [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) for the full 12-minute guided presentation script with talking points and Q&A prep.

---

## 🔧 Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | ✅ | — | GPT-4o-mini + Whisper + TTS |
| `MONGO_URI` | ✅ | `mongodb://localhost:27017` | MongoDB connection string |
| `JWT_SECRET` | ✅ | — | Min 32 chars (use `secrets.token_hex(32)`) |
| `DB_NAME` | — | `emotion_assistant` | MongoDB database name |
| `ENVIRONMENT` | — | `development` | `development` / `production` |
| `LOG_LEVEL` | — | `INFO` | `DEBUG` / `INFO` / `WARNING` |

> **Generate a secure JWT secret:**
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

---

## 📊 ML Model Details

| Component | Value |
|---|---|
| Algorithm | Random Forest (sklearn, 200 trees) |
| Feature Dimensions | 264 (MFCC×3 + Spectral + ZCR + RMS + Chroma) |
| Training Datasets | RAVDESS + TESS + CREMA-D |
| Emotions | happy, sad, angry, fearful, neutral, surprised, disgusted |
| VAD | WebRTC VAD (aggressiveness=2) + energy fallback |
| Deep Features | Optional Wav2Vec2 (facebook/wav2vec2-base, 768-dim) |
| Transcription | OpenAI Whisper-1 (concurrent with ML) |
| Accuracy | ~72–78% on test split |

---

## 🛡️ Security Features

- **JWT HS256** — 7-day expiry, bcrypt-hashed passwords
- **Rate Limiting** — 60 req/min/IP (10/min for auth)
- **Input Sanitization** — null bytes removed, length enforced, whitespace-only rejected
- **Security Headers** — X-Frame-Options, X-XSS-Protection, nosniff, Referrer-Policy
- **Request ID Tracing** — every response has `X-Request-ID` for debugging
- **File Validation** — `.wav` extension + 15MB max enforced
- **CORS** — configurable origins (restrict to your domain in production)

---

## 📈 Monitoring

```bash
# Real-time API analytics
curl http://localhost:8000/api/analytics
```

Returns: endpoint hit counts, avg response times, error rates, uptime.

Backend logs are structured with request IDs and timing:
```
2026-04-16 02:00:01 [INFO] voxmind.access — POST /api/text-predict → 200 (412.3ms) [ip:127.0.0.1] [rid:a3f2c1b8]
```

---

## 🌟 Key Engineering Highlights

> **Mention these in interviews:**

1. **Concurrent async processing** — Whisper transcription + ML prediction run simultaneously with `asyncio.create_task`, cutting voice latency by ~40%
2. **In-memory LRU cache** — 512-entry async cache for LLM responses; ~60-80% cache hit rate reducing API costs
3. **Multilingual pipeline** — langdetect → deep-translator → analyze in English → respond in detected language
4. **Graceful degradation** — system works without OpenAI key (ML results + rule-based fallbacks)
5. **Production middleware stack** — Request ID + access logging + GZip + security headers + rate limiter
6. **Zero-dependency rate limiter** — pure Python in-memory token bucket (no Redis needed)
7. **79 automated tests** — zero database required (full session-scoped MongoDB mocking)

---

## 📄 License

MIT License — see [LICENSE](LICENSE)

---

<div align="center">

*Built with ❤️ using FastAPI · React · MongoDB · scikit-learn · OpenAI · Docker*

**Final Year Project — Production-grade AI SaaS engineering**

</div>
