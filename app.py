"""
app.py
======
Streamlit Web Application for the
Robust Voice Activity Detection & Speech Emotion Recognition System.

Features
--------
• Upload a .wav file → predict emotion + confidence
• Record from microphone (WebRTC)
• Probability bar chart (Plotly)
• LLM-based natural-language interpretation
• Waveform + Mel-spectrogram visualisation
• Download preprocessed audio
"""

import os
import sys
import tempfile
import logging
from pathlib import Path

import numpy as np
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import librosa
import librosa.display
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import soundfile as sf

# ── Page config (MUST be first Streamlit call) ───────────────
st.set_page_config(
    page_title="SpeechEmo AI – Emotion Recognition",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Add project root to path ─────────────────────────────────
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from src.preprocess import preprocess_audio
from src.vad import apply_vad
from src.predict import EmotionPredictor, interpret_emotion_llm, EMOTION_DESCRIPTIONS

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────
MODEL_PATH   = ROOT / "models" / "emotion_model.pkl"
ENCODER_PATH = ROOT / "models" / "label_encoder.pkl"

EMOTION_COLORS = {
    "angry":     "#FF4B4B",
    "happy":     "#FFD700",
    "sad":       "#4B91FF",
    "fearful":   "#A855F7",
    "disgust":   "#22C55E",
    "neutral":   "#94A3B8",
    "surprised": "#FB923C",
}

EMOTION_EMOJI = {
    "angry":     "😠",
    "happy":     "😄",
    "sad":       "😢",
    "fearful":   "😨",
    "disgust":   "🤢",
    "neutral":   "😐",
    "surprised": "😲",
}


# ── Custom CSS ───────────────────────────────────────────────
def inject_css():
    st.markdown(
        """
        <style>
        /* ─── Background & font ─── */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;900&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }
        .stApp {
            background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
            color: #e2e8f0;
        }

        /* ─── Sidebar ─── */
        section[data-testid="stSidebar"] {
            background: rgba(255,255,255,0.04);
            border-right: 1px solid rgba(255,255,255,0.08);
        }

        /* ─── Cards ─── */
        .emo-card {
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.10);
            border-radius: 16px;
            padding: 24px;
            margin: 12px 0;
            backdrop-filter: blur(12px);
            transition: transform 0.2s ease;
        }
        .emo-card:hover { transform: translateY(-2px); }

        /* ─── Emotion result badge ─── */
        .emotion-badge {
            display: inline-block;
            font-size: 2.4rem;
            font-weight: 900;
            letter-spacing: 2px;
            padding: 10px 30px;
            border-radius: 50px;
            margin: 8px 0;
            text-transform: uppercase;
        }

        /* ─── Confidence bar ─── */
        .conf-bar-wrap { background: rgba(255,255,255,0.08); border-radius: 8px; height: 12px; width: 100%; }
        .conf-bar-fill { border-radius: 8px; height: 12px; transition: width 0.6s ease; }

        /* ─── Section headers ─── */
        .section-title {
            font-size: 1.1rem;
            font-weight: 700;
            color: #94A3B8;
            letter-spacing: 1px;
            text-transform: uppercase;
            margin: 24px 0 12px;
        }

        /* ─── Metric boxes ─── */
        div[data-testid="metric-container"] {
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 12px;
            padding: 16px;
        }

        /* ─── Buttons ─── */
        .stButton > button {
            border-radius: 50px !important;
            font-weight: 700 !important;
            background: linear-gradient(90deg, #667eea, #764ba2) !important;
            color: white !important;
            border: none !important;
            padding: 0.5rem 1.8rem !important;
        }
        .stButton > button:hover {
            transform: scale(1.03);
            box-shadow: 0 4px 20px rgba(102,126,234,0.5) !important;
        }

        /* ─── File uploader ─── */
        [data-testid="stFileUploadDropzone"] {
            border: 2px dashed rgba(102,126,234,0.5) !important;
            border-radius: 16px !important;
            background: rgba(102,126,234,0.05) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ── Header ───────────────────────────────────────────────────
def render_header():
    st.markdown(
        """
        <div style='text-align:center;padding:2rem 0 1rem;'>
            <div style='font-size:3.5rem;'>🎙️</div>
            <h1 style='font-size:2.8rem;font-weight:900;
                       background:linear-gradient(90deg,#667eea,#f093fb);
                       -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                       margin:0;'>
                SpeechEmo AI
            </h1>
            <p style='color:#94A3B8;font-size:1.1rem;margin-top:6px;'>
                Robust Voice Activity Detection &amp; Speech Emotion Recognition
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Sidebar ───────────────────────────────────────────────────
def render_sidebar() -> dict:
    with st.sidebar:
        st.markdown("## ⚙️ Settings")

        vad_method = st.selectbox(
            "VAD Method",
            ["auto", "energy", "webrtc"],
            index=0,
            help="Voice Activity Detection algorithm to strip silence.",
        )

        use_llm = st.toggle("🤖 LLM Interpretation", value=True,
                            help="Generate a natural-language explanation of the detected emotion.")

        use_openai = False
        if use_llm:
            use_openai = st.toggle("Use OpenAI (GPT-3.5)", value=False,
                                   help="Requires OPENAI_API_KEY environment variable.")

        st.markdown("---")
        st.markdown("### 📖 About")
        st.markdown(
            """
            **Pipeline**
            1. Load & normalise audio
            2. Spectral denoising
            3. Voice Activity Detection
            4. MFCC + spectral feature extraction
            5. Random Forest classification
            6. Confidence scoring
            7. LLM interpretation
            """
        )

        st.markdown("---")
        st.markdown("### 🏆 Supported Emotions")
        for emo, emoji in EMOTION_EMOJI.items():
            color = EMOTION_COLORS[emo]
            st.markdown(
                f"<span style='color:{color}'>{emoji} {emo.capitalize()}</span>",
                unsafe_allow_html=True,
            )

    return {"vad_method": vad_method, "use_llm": use_llm, "use_openai": use_openai}


# ── Model loader ──────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading model…")
def load_predictor():
    if not MODEL_PATH.exists():
        return None
    return EmotionPredictor(str(MODEL_PATH), str(ENCODER_PATH))


# ── Waveform visualisation ────────────────────────────────────
def plot_waveform(audio: np.ndarray, sr: int, title: str = "Waveform") -> go.Figure:
    t = np.linspace(0, len(audio) / sr, len(audio))
    # Downsample for performance
    step = max(1, len(audio) // 4000)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=t[::step], y=audio[::step],
        mode="lines",
        line=dict(color="#667eea", width=1),
        fill="tozeroy",
        fillcolor="rgba(102,126,234,0.15)",
    ))
    fig.update_layout(
        title=title,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#e2e8f0",
        xaxis=dict(title="Time (s)", gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(title="Amplitude", gridcolor="rgba(255,255,255,0.05)"),
        margin=dict(l=40, r=20, t=40, b=40),
        height=200,
    )
    return fig


def plot_mel_spectrogram(audio: np.ndarray, sr: int) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8, 2.5))
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)

    mel = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=128, fmax=8000)
    mel_db = librosa.power_to_db(mel, ref=np.max)
    img = librosa.display.specshow(
        mel_db, sr=sr, x_axis="time", y_axis="mel",
        fmax=8000, ax=ax, cmap="magma",
    )
    fig.colorbar(img, ax=ax, format="%+2.0f dB")
    ax.set_title("Mel Spectrogram", color="#e2e8f0", pad=6)
    ax.tick_params(colors="#94A3B8")
    for spine in ax.spines.values():
        spine.set_edgecolor("rgba(255,255,255,0.1)")
    return fig


# ── Probability chart ─────────────────────────────────────────
def plot_probabilities(all_probs: dict, predicted: str) -> go.Figure:
    sorted_probs = sorted(all_probs.items(), key=lambda x: x[1], reverse=True)
    labels = [EMOTION_EMOJI.get(e, "") + " " + e.capitalize() for e, _ in sorted_probs]
    values = [v * 100 for _, v in sorted_probs]
    colors = [EMOTION_COLORS.get(e, "#94A3B8") for e, _ in sorted_probs]

    fig = go.Figure(go.Bar(
        y=labels, x=values,
        orientation="h",
        marker=dict(color=colors, line=dict(color="rgba(0,0,0,0)", width=0)),
        text=[f"{v:.1f}%" for v in values],
        textposition="outside",
        textfont=dict(color="#e2e8f0", size=13),
    ))
    fig.update_layout(
        title="Emotion Probabilities",
        xaxis=dict(title="Probability (%)", range=[0, 110],
                   gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(autorange="reversed"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#e2e8f0",
        margin=dict(l=20, r=60, t=40, b=40),
        height=320,
    )
    return fig


# ── Result display ────────────────────────────────────────────
def render_results(result: dict, settings: dict):
    emotion    = result["emotion"]
    confidence = result["confidence"]
    all_probs  = result["all_probs"]
    color      = EMOTION_COLORS.get(emotion, "#667eea")
    emoji      = EMOTION_EMOJI.get(emotion, "🎙️")

    # ── Primary result ──
    st.markdown(
        f"""
        <div class='emo-card' style='border-color:{color}44;text-align:center;'>
            <div style='font-size:4rem;'>{emoji}</div>
            <div class='emotion-badge' style='background:{color}33;color:{color};'>
                {emotion.upper()}
            </div>
            <p style='color:#94A3B8;margin:4px 0;'>Predicted Emotion</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Confidence ──
    col1, col2 = st.columns([2, 1])
    with col1:
        filled_w = int(confidence * 100)
        st.markdown(
            f"""
            <p class='section-title'>Confidence Score</p>
            <div class='conf-bar-wrap'>
                <div class='conf-bar-fill' style='width:{filled_w}%;background:{color};'></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.metric("", f"{confidence*100:.1f}%")

    # ── Probability chart ──
    st.markdown("<p class='section-title'>All Probabilities</p>", unsafe_allow_html=True)
    st.plotly_chart(plot_probabilities(all_probs, emotion), use_container_width=True)

    # ── LLM interpretation ──
    if settings["use_llm"]:
        interp = interpret_emotion_llm(emotion, confidence, use_openai=settings["use_openai"])
        st.markdown("<p class='section-title'>💬 AI Interpretation</p>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='emo-card'><p style='font-size:1.05rem;line-height:1.7;'>{interp}</p></div>",
            unsafe_allow_html=True,
        )


# ── Audio processing helper ───────────────────────────────────
def process_uploaded_audio(
    uploaded_file,
    predictor: EmotionPredictor,
    settings: dict,
):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    try:
        # ── Load raw audio for visualisation ──
        raw_audio, raw_sr = librosa.load(tmp_path, sr=16000, mono=True)

        # ── Preprocessed audio ──
        proc_audio, proc_sr = preprocess_audio(tmp_path)
        vad_audio = apply_vad(proc_audio, proc_sr, method=settings["vad_method"])

        # ── Visualisations ──
        st.markdown("<p class='section-title'>📊 Audio Analysis</p>", unsafe_allow_html=True)
        tab1, tab2, tab3 = st.tabs(["🌊 Waveform", "🎵 After VAD", "🌈 Mel Spectrogram"])

        with tab1:
            st.plotly_chart(plot_waveform(raw_audio, raw_sr, "Original Waveform"), use_container_width=True)
            st.metric("Duration", f"{len(raw_audio)/raw_sr:.2f}s")

        with tab2:
            st.plotly_chart(plot_waveform(vad_audio, proc_sr, "After VAD (Speech Only)"), use_container_width=True)
            pct = 100 * len(vad_audio) / max(len(raw_audio), 1)
            st.metric("Speech Retained", f"{pct:.1f}%")

        with tab3:
            mel_fig = plot_mel_spectrogram(vad_audio, proc_sr)
            st.pyplot(mel_fig, transparent=True)
            plt.close(mel_fig)

        # ── Playback ──
        st.markdown("<p class='section-title'>🔊 Audio Playback</p>", unsafe_allow_html=True)
        col_play1, col_play2 = st.columns(2)
        with col_play1:
            st.caption("Original")
            st.audio(tmp_path)
        with col_play2:
            st.caption("After VAD")
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as vad_tmp:
                sf.write(vad_tmp.name, vad_audio, proc_sr)
                st.audio(vad_tmp.name)

        # ── Predict ──
        with st.spinner("🤖 Analysing emotion…"):
            result = predictor.predict_from_audio(vad_audio, proc_sr, vad_method="energy")

        # ── Display results ──
        st.markdown("---")
        st.markdown("<p class='section-title'>🎯 Prediction Results</p>", unsafe_allow_html=True)
        render_results(result, settings)

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ── Demo mode (no model) ──────────────────────────────────────
def demo_result(settings: dict):
    """Render a fake result when the model hasn't been trained yet."""
    fake = {
        "emotion": "happy",
        "confidence": 0.87,
        "all_probs": {
            "angry": 0.03, "disgust": 0.01, "fearful": 0.02,
            "happy": 0.87, "neutral": 0.04, "sad": 0.02, "surprised": 0.01,
        },
    }
    st.info("⚠️ No trained model found. Showing **demo** output. Run `python -m src.train` to train.")
    render_results(fake, settings)


# ── Main app ──────────────────────────────────────────────────
def main():
    inject_css()
    render_header()

    settings = render_sidebar()
    predictor = load_predictor()

    # ── Input tabs ──
    tab_upload, tab_mic, tab_info = st.tabs(["📁 Upload Audio", "🎤 Microphone", "ℹ️ How It Works"])

    # ──────────────── Upload tab ────────────────
    with tab_upload:
        st.markdown("<p class='section-title'>Upload a .wav Audio File</p>", unsafe_allow_html=True)
        st.markdown(
            "<p style='color:#94A3B8;'>Supported format: WAV (mono/stereo, any sample rate). "
            "Maximum recommended duration: 30 seconds.</p>",
            unsafe_allow_html=True,
        )

        uploaded = st.file_uploader(
            "",
            type=["wav"],
            label_visibility="collapsed",
        )

        if uploaded:
            if predictor is None:
                demo_result(settings)
            else:
                process_uploaded_audio(uploaded, predictor, settings)

    # ──────────────── Microphone tab ────────────
    with tab_mic:
        st.markdown("<p class='section-title'>🎤 Real-Time Microphone Input</p>", unsafe_allow_html=True)

        try:
            from streamlit_webrtc import webrtc_streamer, WebRtcMode, RTCConfiguration
            import queue, threading, av

            RTC_CONFIG = RTCConfiguration({"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]})
            audio_queue: queue.Queue = queue.Queue()

            class AudioProcessor:
                def recv(self, frame: av.AudioFrame) -> av.AudioFrame:
                    audio_arr = frame.to_ndarray()
                    audio_queue.put(audio_arr.flatten().astype(np.float32) / 32768.0)
                    return frame

            ctx = webrtc_streamer(
                key="emotion-mic",
                mode=WebRtcMode.SENDONLY,
                rtc_configuration=RTC_CONFIG,
                media_stream_constraints={"audio": True, "video": False},
                audio_processor_factory=AudioProcessor,
            )

            if ctx.state.playing:
                st.info("🔴 Recording… speak now. Stop to analyse.")

            if st.button("⚡ Analyse Recorded Audio") and not audio_queue.empty():
                chunks = []
                while not audio_queue.empty():
                    chunks.append(audio_queue.get())
                audio_arr = np.concatenate(chunks)
                sr = 48000   # WebRTC default

                if predictor is None:
                    demo_result(settings)
                else:
                    with st.spinner("Analysing…"):
                        result = predictor.predict_from_audio(audio_arr, sr, vad_method=settings["vad_method"])
                    render_results(result, settings)

        except ImportError:
            st.warning(
                "**streamlit-webrtc** is not installed.\n\n"
                "Install with: `pip install streamlit-webrtc av`\n\n"
                "Alternatively, record a clip and upload it via the **Upload Audio** tab."
            )

    # ──────────────── Info tab ──────────────────
    with tab_info:
        st.markdown("## 🧠 How It Works")

        steps = [
            ("🎙️ 1. Audio Input",     "Upload a .wav file or record from your microphone."),
            ("🔧 2. Preprocessing",    "Audio is resampled to 16 kHz, peak-normalised, and spectrally denoised."),
            ("🔇 3. Voice Activity Detection", "Silence is stripped using WebRTC VAD or energy-based VAD."),
            ("📐 4. Feature Extraction", "40 MFCC + Δ + ΔΔ, ZCR, RMS, spectral centroid/bandwidth/rolloff/contrast, chroma features are extracted."),
            ("⚖️ 5. Scaling",          "Features are standardised using a pre-fitted StandardScaler."),
            ("🌲 6. Classification",    "A trained Random Forest Classifier outputs a probability over 7 emotion classes."),
            ("💬 7. Interpretation",   "An LLM (local or GPT-3.5) generates a natural-language explanation."),
        ]

        for title, desc in steps:
            st.markdown(
                f"<div class='emo-card'><strong style='color:#667eea'>{title}</strong>"
                f"<br/><span style='color:#cbd5e1'>{desc}</span></div>",
                unsafe_allow_html=True,
            )

        st.markdown("## 😊 Supported Emotions")
        cols = st.columns(4)
        for i, (emo, desc) in enumerate(EMOTION_DESCRIPTIONS.items()):
            with cols[i % 4]:
                color = EMOTION_COLORS.get(emo, "#94A3B8")
                emoji = EMOTION_EMOJI.get(emo, "🎙️")
                st.markdown(
                    f"<div class='emo-card' style='border-color:{color}44;text-align:center;'>"
                    f"<div style='font-size:2rem;'>{emoji}</div>"
                    f"<strong style='color:{color}'>{emo.capitalize()}</strong>"
                    f"<p style='font-size:0.8rem;color:#94A3B8;margin:4px 0;'>{desc[:60]}…</p>"
                    "</div>",
                    unsafe_allow_html=True,
                )


if __name__ == "__main__":
    main()
