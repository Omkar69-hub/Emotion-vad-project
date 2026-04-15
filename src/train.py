"""
train.py
========
Model training pipeline for Speech Emotion Recognition.

Steps
-----
1. Discover .wav files under data/raw_audio/
2. Parse emotion labels from RAVDESS / TESS / SAVEE filename conventions
3. Preprocess + VAD each clip
4. Extract acoustic features (with optional augmentation)
5. Train a Random Forest Classifier (+ lightweight MLP option)
6. Evaluate on held-out test set
7. Save model, scaler, and label encoder to models/

Run
---
    python -m src.train
    python -m src.train --data_dir data/raw_audio --augment --n_aug 2
"""

import os
import sys
import argparse
import logging
import re
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix
)
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings("ignore")

# Local imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from src.preprocess import preprocess_audio
from src.vad import apply_vad
from src.features import extract_features
from src.augment import augment_audio

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# ── Label-parsing helpers ─────────────────────────────────────

# RAVDESS  03-01-06-01-02-01-12.wav  → emotion digit at position 2 (1-indexed)
RAVDESS_EMOTION_MAP = {
    "01": "neutral", "02": "calm",     "03": "happy",   "04": "sad",
    "05": "angry",   "06": "fearful",  "07": "disgust",  "08": "surprised",
}

# TESS  OAF_angry_01.wav  → word at index 1 after splitting by '_'
TESS_EMOTIONS = {"angry", "disgust", "fear", "happy", "neutral", "sad", "surprised", "ps"}
TESS_REMAP = {"fear": "fearful", "ps": "surprised"}

# SAVEE  DC_a01.wav  → letter prefix before digits
SAVEE_EMOTION_MAP = {
    "a": "angry", "d": "disgust", "f": "fearful",
    "h": "happy", "n": "neutral", "sa": "sad", "su": "surprised",
}

# Canonical emotion set used by the model
CANONICAL_EMOTIONS = ["angry", "disgust", "fearful", "happy", "neutral", "sad", "surprised"]


def parse_emotion_label(file_path: str) -> str | None:
    """
    Attempt to parse the emotion from a filename following RAVDESS, TESS, or
    SAVEE conventions. Returns None if the file cannot be recognised.
    """
    name = Path(file_path).stem  # no extension

    # ── RAVDESS: 03-01-06-01-02-01-12  (hyphen-delimited digits) ──
    if re.match(r"^\d{2}-\d{2}-\d{2}-", name):
        parts = name.split("-")
        code = parts[2]
        return RAVDESS_EMOTION_MAP.get(code)

    # ── TESS: OAF_angry_01 / YAF_disgust_02 ──
    parts = name.split("_")
    if len(parts) >= 2:
        candidate = parts[1].lower()
        if candidate in TESS_EMOTIONS:
            return TESS_REMAP.get(candidate, candidate)

        # Some TESS files have emotion last: happy_01
        candidate = parts[-1].lower().rstrip("0123456789")
        if candidate in TESS_EMOTIONS:
            return TESS_REMAP.get(candidate, candidate)

    # ── SAVEE: DC_a01 / DC_su01 ──
    match = re.search(r"_([a-z]{1,2})\d+$", name)
    if match:
        return SAVEE_EMOTION_MAP.get(match.group(1))

    # ── Generic: filename contains emotion word ──
    lower_name = name.lower()
    for emo in CANONICAL_EMOTIONS:
        if emo in lower_name:
            return emo

    return None


# ── Dataset building ──────────────────────────────────────────

def build_dataset(
    data_dir: str,
    apply_augmentation: bool = False,
    n_augments: int = 2,
    vad_method: str = "auto",
) -> tuple[np.ndarray, list[str]]:
    """
    Walk `data_dir`, preprocess every .wav, extract features, and return
    (X, y) where X is a 2-D feature matrix and y is a list of string labels.
    """
    data_dir = Path(data_dir)
    wav_files = list(data_dir.rglob("*.wav"))

    if not wav_files:
        raise FileNotFoundError(
            f"No .wav files found under '{data_dir}'.\n"
            "Please download RAVDESS / TESS / SAVEE and place audio in data/raw_audio/."
        )

    logger.info(f"Found {len(wav_files)} audio files.")

    X, y = [], []
    skipped = 0

    for fp in wav_files:
        label = parse_emotion_label(str(fp))
        if label is None or label not in CANONICAL_EMOTIONS:
            skipped += 1
            continue

        try:
            audio, sr = preprocess_audio(str(fp))
            audio = apply_vad(audio, sr, method=vad_method)
            feat = extract_features(audio, sr)
            X.append(feat)
            y.append(label)

            # Data augmentation
            if apply_augmentation:
                for _ in range(n_augments):
                    aug_audio = augment_audio(audio, sr)
                    aug_feat  = extract_features(aug_audio, sr)
                    X.append(aug_feat)
                    y.append(label)

        except Exception as exc:
            logger.warning(f"[skip] {fp.name}: {exc}")
            skipped += 1

    logger.info(
        f"Dataset built: {len(X)} samples ({skipped} skipped). "
        f"Labels: {sorted(set(y))}"
    )

    return np.array(X, dtype=np.float32), y


# ── Model selection ───────────────────────────────────────────

def get_classifier(model_type: str = "random_forest") -> object:
    """Factory: return a configured sklearn classifier."""
    if model_type == "random_forest":
        return RandomForestClassifier(
            n_estimators=300,
            max_depth=None,
            min_samples_split=2,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )
    if model_type == "gradient_boosting":
        return GradientBoostingClassifier(
            n_estimators=200, learning_rate=0.1, max_depth=5, random_state=42
        )
    if model_type == "svm":
        return SVC(
            kernel="rbf", C=10, gamma="scale",
            probability=True, class_weight="balanced", random_state=42
        )
    raise ValueError(f"Unknown model_type: {model_type}")


# ── Training & evaluation ─────────────────────────────────────

def train_and_evaluate(
    X: np.ndarray,
    y: list[str],
    model_type: str = "random_forest",
    test_size: float = 0.20,
    output_dir: str = "models",
) -> dict:
    """
    Encode labels, split data, train, evaluate, and persist artefacts.

    Returns a dict of evaluation metrics.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # ── Label encoding ──
    le = LabelEncoder()
    y_enc = le.fit_transform(y)
    logger.info(f"Classes: {list(le.classes_)}")

    # ── Train/test split (stratified) ──
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_enc, test_size=test_size, random_state=42, stratify=y_enc
    )
    logger.info(f"Train: {len(X_train)}, Test: {len(X_test)}")

    # ── Build sklearn Pipeline (scaler + classifier) ──
    clf = get_classifier(model_type)
    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("clf",    clf),
    ])

    # ── Fit ──
    logger.info(f"Training {model_type} ...")
    pipeline.fit(X_train, y_train)

    # ── Evaluate ──
    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    report = classification_report(
        y_test, y_pred, target_names=le.classes_, output_dict=True
    )
    cm = confusion_matrix(y_test, y_pred)

    logger.info(f"\nAccuracy: {acc:.4f}")
    logger.info("\n" + classification_report(y_test, y_pred, target_names=le.classes_))

    # ── Save artefacts ──
    model_path = output_dir / "emotion_model.pkl"
    le_path    = output_dir / "label_encoder.pkl"
    cm_path    = output_dir / "confusion_matrix.npy"

    joblib.dump(pipeline, model_path)
    joblib.dump(le, le_path)
    np.save(cm_path, cm)

    logger.info(f"Model saved  → {model_path}")
    logger.info(f"Encoder saved → {le_path}")

    return {
        "accuracy": acc,
        "report": report,
        "confusion_matrix": cm,
        "classes": list(le.classes_),
    }


# ── Entry point ───────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(description="Train the Speech Emotion Recognition model.")
    p.add_argument("--data_dir",   default="data/raw_audio",  help="Root folder with .wav files")
    p.add_argument("--model_dir",  default="models",          help="Where to save model artefacts")
    p.add_argument("--model_type", default="random_forest",
                   choices=["random_forest", "gradient_boosting", "svm"])
    p.add_argument("--augment",    action="store_true",        help="Enable data augmentation")
    p.add_argument("--n_aug",      type=int, default=2,        help="Augmented copies per sample")
    p.add_argument("--vad",        default="auto",
                   choices=["auto", "energy", "webrtc"],       help="VAD method")
    p.add_argument("--test_size",  type=float, default=0.20,   help="Test set fraction")
    return p.parse_args()


def main():
    args = parse_args()

    logger.info("=== Speech Emotion Recognition — Training Pipeline ===")
    logger.info(f"Data dir  : {args.data_dir}")
    logger.info(f"Model type: {args.model_type}")
    logger.info(f"Augment   : {args.augment} (×{args.n_aug})")

    X, y = build_dataset(
        data_dir=args.data_dir,
        apply_augmentation=args.augment,
        n_augments=args.n_aug,
        vad_method=args.vad,
    )

    metrics = train_and_evaluate(
        X, y,
        model_type=args.model_type,
        test_size=args.test_size,
        output_dir=args.model_dir,
    )

    logger.info(f"\n✅ Training complete! Final accuracy: {metrics['accuracy']:.4f}")


if __name__ == "__main__":
    main()
