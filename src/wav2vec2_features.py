"""
wav2vec2_features.py
====================
Optional advanced module: Wav2Vec2-based feature extraction using
HuggingFace Transformers.

This module can be used as a drop-in replacement for the handcrafted
`features.extract_features()` function when a higher-quality embedding
is desired (at the cost of compute time).

Usage
-----
    from src.wav2vec2_features import Wav2Vec2FeatureExtractor
    extractor = Wav2Vec2FeatureExtractor()
    embedding = extractor.extract(audio_np, sr=16000)  # → (768,) float32
"""

from __future__ import annotations
import logging
import numpy as np

logger = logging.getLogger(__name__)

_MODEL_ID = "facebook/wav2vec2-base"


class Wav2Vec2FeatureExtractor:
    """
    Lazily loads facebook/wav2vec2-base on first use.
    Returns mean-pooled hidden states as a 768-dim float32 vector.
    """

    def __init__(self, model_id: str = _MODEL_ID, device: str = "cpu"):
        self.model_id = model_id
        self.device   = device
        self._processor = None
        self._model     = None

    # ── Lazy loader ──────────────────────────────────────────
    def _load(self):
        try:
            import torch
            from transformers import Wav2Vec2Processor, Wav2Vec2Model

            if self._processor is None:
                logger.info(f"[Wav2Vec2] Loading '{self.model_id}' on {self.device} …")
                self._processor = Wav2Vec2Processor.from_pretrained(self.model_id)
                self._model     = Wav2Vec2Model.from_pretrained(self.model_id)
                self._model.to(self.device)
                self._model.eval()
                logger.info("[Wav2Vec2] Model ready.")
        except ImportError as exc:
            raise ImportError(
                "torch and transformers are required. "
                "pip install torch transformers"
            ) from exc

    # ── Feature extraction ───────────────────────────────────
    def extract(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """
        Parameters
        ----------
        audio : np.ndarray  mono float32 waveform
        sr    : int         sample rate (will resample to 16 kHz if needed)

        Returns
        -------
        np.ndarray of shape (768,) — mean-pooled transformer hidden states
        """
        import torch

        self._load()

        # Resample if needed
        if sr != 16000:
            import torchaudio
            audio_tensor = torch.tensor(audio).unsqueeze(0).float()
            resampler = torchaudio.transforms.Resample(sr, 16000)
            audio = resampler(audio_tensor).squeeze(0).numpy()

        inputs = self._processor(
            audio, sampling_rate=16000, return_tensors="pt", padding=True
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self._model(**inputs)

        # (1, T, 768) → mean over T → (768,)
        hidden = outputs.last_hidden_state.squeeze(0).cpu().numpy()
        return np.mean(hidden, axis=0).astype(np.float32)

    def batch_extract(self, audio_list: list[np.ndarray], sr: int) -> np.ndarray:
        """
        Extract features for a list of waveforms.

        Returns
        -------
        np.ndarray of shape (N, 768)
        """
        return np.stack([self.extract(a, sr) for a in audio_list])


# ── CLI demo ─────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    import librosa

    if len(sys.argv) < 2:
        print("Usage: python -m src.wav2vec2_features <audio.wav>")
        sys.exit(1)

    audio, sr = librosa.load(sys.argv[1], sr=16000, mono=True)
    extractor = Wav2Vec2FeatureExtractor()
    embedding = extractor.extract(audio, sr)
    print(f"Embedding shape : {embedding.shape}")
    print(f"Sample (first 8): {embedding[:8]}")
