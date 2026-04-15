import sys
import os
from pathlib import Path

# Add the project root to sys.path so we can import from ml-model
ROOT_DIR = Path(__file__).parent.parent
ML_MODEL_DIR = ROOT_DIR / "ml-model"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(ML_MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(ML_MODEL_DIR))

# Now we can import the predictor
from src.predict import EmotionPredictor

MODEL_PATH = ML_MODEL_DIR / "models" / "emotion_model.pkl"
ENCODER_PATH = ML_MODEL_DIR / "models" / "label_encoder.pkl"

_predictor_instance = None

def get_predictor():
    global _predictor_instance
    if _predictor_instance is None:
        try:
            _predictor_instance = EmotionPredictor(str(MODEL_PATH), str(ENCODER_PATH))
            print("Successfully loaded ML model for backend API.")
        except Exception as e:
            print(f"Warning: Could not load ML model. Has it been trained? Error: {e}")
            _predictor_instance = None
    return _predictor_instance

def predict_audio_file(file_path: str) -> dict:
    """
    Run prediction on a temporary audio file saved from the API.
    """
    predictor = get_predictor()
    if not predictor:
        raise RuntimeError("Model is not loaded. Please train the model first.")
        
    return predictor.predict_from_file(file_path, vad_method="auto", interpret=False)
