"""
__init__.py  — makes src/ a proper Python package.

Public API shortcuts
--------------------
    from src import preprocess_audio, apply_vad, extract_features, predict_emotion
"""

from src.preprocess import preprocess_audio
from src.vad import apply_vad
from src.features import extract_features
from src.predict import predict_emotion, EmotionPredictor

__all__ = [
    "preprocess_audio",
    "apply_vad",
    "extract_features",
    "predict_emotion",
    "EmotionPredictor",
]
