# Architecture: Multimodal Emotion-Aware AI SaaS
# VoxMind AI — Technical Architecture Documentation

## System Architecture Overview

```mermaid
graph TB
    subgraph "Client Layer"
        B1[React SPA<br/>Vite + CSS Variables]
        B2[Auth Pages<br/>JWT Login/Signup]
        B3[Chat UI<br/>Voice + Text]
        B4[Dashboard<br/>Recharts Analytics]
        B5[Profile<br/>PDF Export]
    end

    subgraph "API Gateway (FastAPI)"
        A1[JWT Middleware<br/>Auth Guard]
        A2[Rate Limiter<br/>60 req/min/IP]
        A3[Request ID<br/>Tracing]
        A4[Security Headers<br/>XSS/CSRF/CSP]
        A5[GZip Compression]
    end

    subgraph "Business Logic"
        C1[Auth Service<br/>bcrypt + jose]
        C2[ML Predictor<br/>Random Forest]
        C3[LLM Service<br/>GPT-4o-mini]
        C4[Whisper TTS<br/>OpenAI Audio]
        C5[Copilot Engine<br/>Pattern Analysis]
        C6[Report Generator<br/>fpdf2 PDF]
    end

    subgraph "ML Pipeline"
        D1[VAD<br/>WebRTC]
        D2[Feature Extraction<br/>MFCC+ZCR+RMS+Chroma]
        D3[Random Forest<br/>264-dim features]
        D4[Wav2Vec2<br/>768-dim embeddings]
    end

    subgraph "External APIs"
        E1[OpenAI GPT-4o-mini<br/>Emotion Analysis + Chat]
        E2[Whisper-1<br/>Speech-to-Text]
        E3[TTS API<br/>Text-to-Speech MP3]
    end

    subgraph "Data Layer"
        F1[(MongoDB Atlas<br/>emotion_logs)]
        F2[(MongoDB Atlas<br/>users)]
        F3[(MongoDB Atlas<br/>chat_sessions)]
        F4[LRU Cache<br/>In-Memory 512 entries]
    end

    B1 --> A1
    A1 --> A2 --> A3 --> A4 --> A5
    A5 --> C1 & C2 & C3 & C5 & C6
    C2 --> D1 --> D2 --> D3
    C3 --> E1 & E2 & E3
    C3 --> F4
    C1 & C2 & C3 & C5 --> F1 & F2 & F3
```

---

## Data Flow Diagrams

### Voice Emotion Analysis Flow

```mermaid
sequenceDiagram
    participant User
    participant React
    participant FastAPI
    participant ML
    participant Whisper
    participant GPT4

    User->>React: Upload/Record WAV
    React->>FastAPI: POST /api/predict (multipart)
    FastAPI->>FastAPI: Validate file (.wav, <15MB)

    par Concurrent Processing
        FastAPI->>ML: predict_audio_file(path)
        ML->>ML: VAD → Feature Extraction
        ML->>ML: Random Forest predict()
        ML-->>FastAPI: {emotion, confidence, all_probs}
    and
        FastAPI->>Whisper: transcribe_audio(path)
        Whisper->>Whisper: OpenAI Whisper-1
        Whisper-->>FastAPI: transcription text
    end

    FastAPI->>GPT4: analyze_emotion_with_llm(emotion, transcript)
    Note over GPT4: LRU cache check first
    GPT4-->>FastAPI: {explanation, mental_state, suggestion}

    FastAPI->>MongoDB: Insert emotion_log
    FastAPI-->>React: EmotionLogResponse JSON
    React->>React: Render emotion card + probability bars
    React->>FastAPI: POST /api/chat (for AI response)
    FastAPI->>GPT4: generate_chat_response(emotion, history)
    GPT4-->>FastAPI: empathetic response text
    FastAPI-->>React: {response: "..."}
    React->>User: Display AI response + 🔊 TTS button
```

### Text Emotion Analysis Flow

```mermaid
sequenceDiagram
    participant User
    participant React
    participant FastAPI
    participant LangDetect
    participant Translator
    participant GPT4
    participant MongoDB

    User->>React: Type text input
    React->>FastAPI: POST /api/text-predict {text}
    FastAPI->>FastAPI: sanitize_text() — trim, null bytes, length

    FastAPI->>LangDetect: detect_language(text)
    LangDetect-->>FastAPI: lang_code (e.g. "es")

    alt Non-English
        FastAPI->>Translator: translate_to_english(text, lang)
        Translator-->>FastAPI: english_text
    end

    FastAPI->>GPT4: analyze_text_emotion(english_text)
    Note over GPT4: Check LRU cache first
    GPT4-->>FastAPI: {emotion, confidence, all_probs, explanation...}

    alt Non-English
        FastAPI->>Translator: translate response back to original lang
    end

    FastAPI->>MongoDB: insert emotion_log
    FastAPI-->>React: EmotionLogResponse
```

### AI Copilot Flow

```mermaid
sequenceDiagram
    participant React
    participant FastAPI
    participant CopilotService
    participant MongoDB

    React->>FastAPI: GET /api/copilot
    FastAPI->>MongoDB: Find last 20 logs for user
    MongoDB-->>FastAPI: emotion_logs[]
    FastAPI->>CopilotService: analyze_emotion_patterns(logs)
    CopilotService-->>FastAPI: {dominant, negative_ratio, trend, ...}
    FastAPI->>CopilotService: generate_copilot_insight(patterns, name)
    CopilotService-->>FastAPI: {greeting, insight, recommendations, quote, alert}
    FastAPI->>CopilotService: check_emotion_alert(patterns)
    CopilotService-->>FastAPI: alert | null
    FastAPI-->>React: {insight, patterns, generated_at}
    React->>React: Render CopilotWidget with insight + recommendations
```

---

## Database Schema

### Collection: `users`
```json
{
  "_id": "uuid4",
  "email": "user@example.com",
  "name": "John Doe",
  "password_hash": "$2b$12$...",
  "created_at": "ISODate",
  "preferences": {
    "theme": "dark | light",
    "voice": "nova | alloy | echo | fable | onyx | shimmer",
    "language": "en"
  }
}
```

**Indexes:** `{email: 1}` (unique)

### Collection: `emotion_logs`
```json
{
  "_id": "uuid4",
  "user_id": "uuid4 | null",
  "input_type": "voice | text",
  "filename": "recording.wav | null",
  "input_content": "transcription or raw text (max 500 chars)",
  "emotion": "happy | sad | angry | fearful | neutral | surprised | disgusted",
  "confidence": 0.87,
  "all_probs": {"happy": 0.87, "sad": 0.05, "...": "..."},
  "explanation": "LLM-generated empathetic explanation",
  "mental_state": "LLM cognitive assessment",
  "suggestion": "LLM actionable tip",
  "sentiment_score": 0.65,
  "detected_language": "en | es | fr | ...",
  "timestamp": "ISODate"
}
```

**Indexes:** `{user_id: 1, timestamp: -1}`, `{timestamp: -1}`

### Collection: `chat_sessions`
```json
{
  "user_id": "uuid4",
  "messages": [
    {"role": "user", "content": "...", "emotion": "...", "timestamp": "ISODate"},
    {"role": "assistant", "content": "...", "timestamp": "ISODate"}
  ],
  "updated_at": "ISODate"
}
```

---

## API Endpoints Reference

| Method | Endpoint | Auth | Description | Response |
|--------|----------|------|-------------|----------|
| `GET`  | `/api/health` | No | System health + features | `{status, version, database, features}` |
| `POST` | `/api/auth/signup` | No | Register new user | `TokenResponse` |
| `POST` | `/api/auth/login` | No | Get JWT token | `TokenResponse` |
| `GET`  | `/api/auth/me` | JWT | Current user info | `UserResponse` |
| `POST` | `/api/predict` | Optional | Voice WAV emotion analysis | `EmotionLogResponse` |
| `POST` | `/api/text-predict` | Optional | Text emotion analysis (multilingual) | `EmotionLogResponse` |
| `POST` | `/api/chat` | Optional | Emotion-aware AI chatbot | `{response, emotion_context}` |
| `GET`  | `/api/history` | Optional | Paginated emotion log history | `EmotionLogResponse[]` |
| `GET`  | `/api/dashboard` | Optional | Analytics (charts + wellness) | `DashboardResponse` |
| `GET`  | `/api/copilot` | Optional | AI proactive insight + alert | `{insight, patterns}` |
| `GET`  | `/api/insights` | Optional | Weekly/daily emotion summary | `SummaryResponse` |
| `GET`  | `/api/profile` | JWT | User + emotion stats + alert | `ProfileResponse` |
| `POST` | `/api/tts` | Optional | Text → MP3 audio (OpenAI TTS) | `audio/mpeg bytes` |
| `GET`  | `/api/report/export` | JWT | PDF emotion report download | `application/pdf` |
| `GET`  | `/api/analytics` | No | API usage stats | `AnalyticsResponse` |
| `WS`   | `/ws/realtime` | No | Real-time WebSocket text analysis | WebSocket stream |

---

## ML Model Architecture

```
Audio Input (WAV, 16kHz mono)
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│                    Preprocessing                             │
│  • Resample to 16kHz  • Normalize amplitude  • Trim silence  │
└──────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│               Voice Activity Detection (VAD)                 │
│  • WebRTC VAD (aggressiveness=2)  • Energy-threshold fallback│
└──────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│                 Feature Extraction (264-dim)                  │
│                                                              │
│  MFCC (40 coefficients):                                     │
│  • MFCC, ΔMFCC, ΔΔMFCC → 120 dims                           │
│                                                              │
│  Spectral Features:                                          │
│  • Centroid, Bandwidth, Rolloff, Contrast → 30 dims         │
│                                                              │
│  Energy Features:                                            │
│  • ZCR (Zero-Crossing Rate) → 1 dim                         │
│  • RMS Energy → 1 dim                                        │
│                                                              │
│  Chroma Features:                                            │
│  • 12 pitch classes → 12 dims                               │
└──────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│            Random Forest Classifier (sklearn)                 │
│  • 200 trees, max_depth=None, class_weight=balanced          │
│  • Trained on: RAVDESS + TESS + CREMA-D                      │
│  • 7 classes: happy, sad, angry, fearful, neutral,           │
│               surprised, disgusted                           │
│  • Output: emotion label + probability per class             │
└──────────────────────────────────────────────────────────────┘
       │
       ▼
  {emotion, confidence, all_probs}
```

---

## Security Architecture

| Layer | Mechanism | Details |
|-------|-----------|---------|
| **Authentication** | JWT HS256 | 7-day expiry, bcrypt passwords, jose library |
| **Authorization** | Optional/Required deps | `get_current_user` vs `get_optional_user` |
| **Rate Limiting** | In-memory token bucket | 60 req/min/IP general, 10/min signup |
| **Input Sanitization** | `sanitize_text()` | Null bytes, strip, max length enforcement |
| **Security Headers** | Middleware | X-Frame-Options, X-XSS-Protection, nosniff, Referrer-Policy |
| **CORS** | FastAPI CORS | Configurable origins (restrict in production) |
| **Compression** | GZip | min 1000 bytes |
| **Tracing** | Request ID | X-Request-ID header on every response |
| **File Validation** | Extension + size | .wav only, max 15MB |

---

## Performance Characteristics

| Metric | Value |
|--------|-------|
| Voice prediction latency | ~1.5–3s (ML + Whisper concurrent) |
| Text prediction latency | ~0.5–1s (LLM cached: <50ms) |
| Chat response latency | ~0.8–2s |
| LRU cache hit rate | ~60–80% for repeated emotions |
| Frontend bundle (gzip) | ~200KB CSS+JS (lazy-loaded) |
| PDF report generation | <500ms |
| Health check | <20ms |
| MongoDB query (indexed) | <10ms |
