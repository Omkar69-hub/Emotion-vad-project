"""
predict.py
==========
Inference module for the trained Speech Emotion Recognition model.

Supports:
  • File-based prediction (single .wav)
  • Raw waveform prediction (numpy array)
  • Optional Wav2Vec2-based feature extraction
  • LLM-based emotion interpretation
"""

import os
import sys
import logging
import numpy as np
import joblib
from pathlib import Path

# Local imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from src.preprocess import preprocess_audio
from src.vad import apply_vad
from src.features import extract_features

logger = logging.getLogger(__name__)

# ── Paths ────────────────────────────────────────────────────
MODEL_DIR   = Path(__file__).parent.parent / "models"
MODEL_PATH  = MODEL_DIR / "emotion_model.pkl"
ENCODER_PATH = MODEL_DIR / "label_encoder.pkl"


# ── LLM interpretation ────────────────────────────────────────

# Handcrafted interpretations (used as fallback or without LLM)
EMOTION_DESCRIPTIONS = {
    "angry":     "The speaker sounds tense, irritated, or agitated. They may be upset or frustrated.",
    "happy":     "The speaker sounds cheerful, enthusiastic, and in a positive mood.",
    "sad":       "The speaker sounds downcast, melancholic, or emotionally low.",
    "fearful":   "The speaker sounds anxious, stressed, or scared — possibly under pressure.",
    "disgust":   "The speaker sounds repulsed, disapproving, or deeply displeased.",
    "neutral":   "The speaker sounds calm, composed, and emotionally balanced.",
    "surprised": "The speaker sounds startled or astonished — reacting to something unexpected.",
}


def interpret_emotion_llm(emotion: str, confidence: float, use_openai: bool = False) -> str:
    """
    Generate a natural-language interpretation of the predicted emotion.

    If `use_openai=True`, calls the OpenAI Chat API (requires OPENAI_API_KEY in env).
    Otherwise returns a curated local description.

    Parameters
    ----------
    emotion    : str   predicted emotion label
    confidence : float probability [0, 1]
    use_openai : bool  enable OpenAI GPT interpretation

    Returns
    -------
    str — human-readable explanation
    """
    base_description = EMOTION_DESCRIPTIONS.get(emotion, f"The speaker expresses {emotion}.")
    conf_pct = confidence * 100

    if not use_openai:
        return (
            f"🔍 **Detected Emotion: {emotion.capitalize()}** "
            f"({conf_pct:.1f}% confidence)\n\n"
            f"{base_description}"
        )

    # ── OpenAI path ──
    try:
        import openai

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError("OPENAI_API_KEY not set.")

        client = openai.OpenAI(api_key=api_key)
        prompt = (
            f"A speech emotion recognition system detected the emotion '{emotion}' "
            f"with {conf_pct:.1f}% confidence. "
            "Write a brief (2–3 sentence) empathetic interpretation explaining what this "
            "might mean about the speaker's state of mind. Be concise and professional."
        )

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=120,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()

    except Exception as exc:
        logger.warning(f"[LLM] OpenAI call failed ({exc}). Using local description.")
        return base_description


# ── Wav2Vec2 feature extraction (optional) ───────────────────

def extract_wav2vec2_features(audio: np.ndarray, sr: int) -> np.ndarray:
    """
    Extract frame-level hidden states from facebook/wav2vec2-base and return
    a mean-pooled 768-dim vector.

    Requirements: torch, torchaudio, transformers
    """
    try:
        import torch
        from transformers import Wav2Vec2Processor, Wav2Vec2Model
        import torchaudio

        model_id = "facebook/wav2vec2-base"
        logger.info(f"[Wav2Vec2] Loading {model_id} ...")

        processor = Wav2Vec2Processor.from_pretrained(model_id)
        model = Wav2Vec2Model.from_pretrained(model_id)
        model.eval()

        # Resample to 16 kHz if needed
        if sr != 16000:
            audio_tensor = torch.tensor(audio).unsqueeze(0)
            resampler = torchaudio.transforms.Resample(sr, 16000)
            audio = resampler(audio_tensor).squeeze(0).numpy()
            sr = 16000

        inputs = processor(audio, sampling_rate=sr, return_tensors="pt", padding=True)

        with torch.no_grad():
            outputs = model(**inputs)

        # Mean-pool over time dimension → (768,)
        hidden = outputs.last_hidden_state.squeeze(0).numpy()
        return np.mean(hidden, axis=0).astype(np.float32)

    except ImportError:
        logger.warning("[Wav2Vec2] torch/transformers not installed. Falling back to handcrafted features.")
        return None
    except Exception as exc:
        logger.warning(f"[Wav2Vec2] Feature extraction failed: {exc}")
        return None


# ── Core prediction ──────────────────────────────────────────

class EmotionPredictor:
    """
    Loads the trained sklearn Pipeline and LabelEncoder once, then exposes
    predict() for repeated inference with zero I/O overhead.
    """

    def __init__(
        self,
        model_path: str = str(MODEL_PATH),
        encoder_path: str = str(ENCODER_PATH),
    ):
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}\n"
                "Run 'python -m src.train' first."
            )

        self.pipeline = joblib.load(model_path)
        self.label_encoder = joblib.load(encoder_path)
        logger.info(f"[Predictor] Model loaded. Classes: {list(self.label_encoder.classes_)}")

    # ── Predict from raw waveform ──
    def predict_from_audio(
        self,
        audio: np.ndarray,
        sr: int,
        vad_method: str = "auto",
    ) -> dict:
        """
        Run the full inference pipeline on an audio waveform.

        Returns
        -------
        dict with keys:
          emotion    : str   predicted class label
          confidence : float probability of predicted class
          all_probs  : dict  {label: probability} for all classes
        """
        # 1) VAD
        audio_vad = apply_vad(audio, sr, method=vad_method)

        # 2) Feature extraction
        features = extract_features(audio_vad, sr)
        features = features.reshape(1, -1)

        # 3) Model inference
        probs = self.pipeline.predict_proba(features)[0]
        pred_idx = int(np.argmax(probs))
        emotion = self.label_encoder.classes_[pred_idx]
        confidence = float(probs[pred_idx])

        all_probs = {
            cls: float(probs[i])
            for i, cls in enumerate(self.label_encoder.classes_)
        }

        return {
            "emotion":    emotion,
            "confidence": confidence,
            "all_probs":  all_probs,
        }

    # ── Predict from file ──
    def predict_from_file(
        self,
        file_path: str,
        vad_method: str = "auto",
        interpret: bool = False,
        use_openai_llm: bool = False,
    ) -> dict:
        """
        Full pipeline: load file → preprocess → VAD → predict.

        Parameters
        ----------
        file_path     : str   path to .wav file
        vad_method    : str   'auto' | 'energy' | 'webrtc'
        interpret     : bool  include LLM-generated text interpretation
        use_openai_llm: bool  use OpenAI API for interpretation

        Returns
        -------
        dict including all fields from predict_from_audio plus optionally
        'interpretation': str
        """
        audio, sr = preprocess_audio(file_path)
        result = self.predict_from_audio(audio, sr, vad_method=vad_method)

        if interpret:
            result["interpretation"] = interpret_emotion_llm(
                result["emotion"], result["confidence"], use_openai=use_openai_llm
            )

        return result


# ── Functional convenience wrapper ────────────────────────────

_predictor_cache: EmotionPredictor | None = None


def predict_emotion(
    file_path: str,
    model_path: str = str(MODEL_PATH),
    encoder_path: str = str(ENCODER_PATH),
    vad_method: str = "auto",
    interpret: bool = True,
    use_openai_llm: bool = False,
) -> dict:
    """
    Module-level convenience function.
    Caches the predictor between calls to avoid redundant model loading.
    """
    global _predictor_cache
    if _predictor_cache is None:
        _predictor_cache = EmotionPredictor(model_path, encoder_path)

    return _predictor_cache.predict_from_file(
        file_path,
        vad_method=vad_method,
        interpret=interpret,
        use_openai_llm=use_openai_llm,
    )


# ── CLI ──────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Predict emotion from a .wav file.")
    parser.add_argument("audio_file",          help="Path to .wav file")
    parser.add_argument("--vad",  default="auto", choices=["auto", "energy", "webrtc"])
    parser.add_argument("--interpret", action="store_true", help="Add LLM interpretation")
    parser.add_argument("--openai",    action="store_true", help="Use OpenAI for interpretation")
    args = parser.parse_args()

    result = predict_emotion(
        args.audio_file,
        vad_method=args.vad,
        interpret=args.interpret,
        use_openai_llm=args.openai,
    )

    print(f"\n🎙️  Predicted Emotion : {result['emotion'].upper()}")
    print(f"📊  Confidence        : {result['confidence']*100:.1f}%")
    print("\n📈  All Probabilities:")
    for emo, prob in sorted(result["all_probs"].items(), key=lambda x: -x[1]):
        bar = "█" * int(prob * 30)
        print(f"    {emo:12s} {prob*100:5.1f}%  {bar}")

    if "interpretation" in result:
        print(f"\n💬  {result['interpretation']}")
