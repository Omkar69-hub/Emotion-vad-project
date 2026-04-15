"""
dataset_download.py
===================
Helper script to download and set up publicly available emotion speech datasets.

Supported datasets
------------------
• RAVDESS  — Ryerson Audio-Visual Database of Emotional Speech and Song
             (requires manual download from Zenodo; link provided)
• TESS     — Toronto Emotional Speech Set
             (publicly available on Kaggle)
• SAVEE    — Surrey Audio-Visual Expressed Emotion
             (from Imperial College London)

This script:
  1. Creates data/raw_audio/ directory
  2. Prints download instructions for each dataset
  3. Organises existing downloads if already present

Run
---
    python -m src.dataset_download
"""

import os
import sys
import shutil
from pathlib import Path

ROOT     = Path(__file__).parent.parent
DATA_DIR = ROOT / "data" / "raw_audio"


DATASET_INSTRUCTIONS = {
    "RAVDESS": {
        "url": "https://zenodo.org/record/1188976",
        "description": (
            "RAVDESS: 24 professional actors, 8 emotions, ~1500 audio clips.\n"
            "Download the audio-only version (Audio_Speech_Actors_01-24.zip).\n"
            "Extract so that .wav files are under: data/raw_audio/RAVDESS/\n"
            "Filename format: 03-01-06-01-02-01-12.wav\n"
            "  Position 3 (1-indexed) = emotion code:\n"
            "  01=neutral, 02=calm, 03=happy, 04=sad, 05=angry, 06=fearful, 07=disgust, 08=surprised"
        ),
        "filename_example": "03-01-06-01-02-01-12.wav",
    },
    "TESS": {
        "url": "https://www.kaggle.com/datasets/ejlok1/toronto-emotional-speech-set-tess",
        "description": (
            "TESS: 2 actresses, 7 emotions × 200 target words = 2800 clips.\n"
            "Download from Kaggle and extract so .wav files are under: data/raw_audio/TESS/\n"
            "Filename format: OAF_angry_01.wav  or  YAF_disgust_05.wav\n"
            "Emotion is the second underscore-delimited segment."
        ),
        "filename_example": "OAF_happy_012.wav",
    },
    "SAVEE": {
        "url": "http://kahlan.eps.surrey.ac.uk/savee/",
        "description": (
            "SAVEE: 4 male actors, 7 emotions, 480 clips.\n"
            "Download and place .wav files under: data/raw_audio/SAVEE/\n"
            "Filename format: DC_a01.wav\n"
            "  Letter prefix before digits = emotion:\n"
            "  a=angry, d=disgust, f=fearful, h=happy, n=neutral, sa=sad, su=surprised"
        ),
        "filename_example": "DC_sa01.wav",
    },
}


def print_setup_instructions():
    print("\n" + "═" * 70)
    print("  DATASET DOWNLOAD & SETUP GUIDE")
    print("═" * 70)
    print(f"\nTarget directory: {DATA_DIR.resolve()}\n")

    for name, info in DATASET_INSTRUCTIONS.items():
        print(f"{'─' * 70}")
        print(f"  📦 {name}")
        print(f"  URL: {info['url']}")
        print()
        for line in info["description"].split("\n"):
            print(f"    {line}")
        print()

    print("═" * 70)
    print("\nAfter placing files, run the training pipeline:")
    print("    python -m src.train --data_dir data/raw_audio\n")


def scan_existing_files() -> dict[str, int]:
    """Count .wav files already present per dataset sub-folder."""
    counts = {}
    if not DATA_DIR.exists():
        return counts
    for subdir in DATA_DIR.iterdir():
        if subdir.is_dir():
            wav_count = len(list(subdir.rglob("*.wav")))
            counts[subdir.name] = wav_count
    return counts


def create_directory_structure():
    """Create the expected directory layout."""
    dirs = [
        DATA_DIR / "RAVDESS",
        DATA_DIR / "TESS",
        DATA_DIR / "SAVEE",
        ROOT / "data" / "processed",
        ROOT / "models",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    print(f"✅ Directory structure created under {ROOT.resolve()}")


def create_demo_audio():
    """
    Generate a very short synthetic 'demo' WAV file so that the app can
    be demonstrated without any real dataset.
    Requires numpy + soundfile only.
    """
    try:
        import numpy as np
        import soundfile as sf

        demo_dir = DATA_DIR / "demo"
        demo_dir.mkdir(parents=True, exist_ok=True)

        sr = 16000
        duration = 2.0
        t = np.linspace(0, duration, int(sr * duration))

        # Generate 7 tonal clips, one per emotion (different frequencies)
        emotions = ["angry", "happy", "sad", "fearful", "disgust", "neutral", "surprised"]
        freqs    = [220,      440,    180,    300,       260,       330,       500]

        for emo, freq in zip(emotions, freqs):
            tone = (0.5 * np.sin(2 * np.pi * freq * t)).astype(np.float32)
            # Filename matches generic pattern: emotion word in name
            out_path = demo_dir / f"demo_{emo}_01.wav"
            sf.write(str(out_path), tone, sr, subtype="PCM_16")

        print(f"✅ Demo synthetic audio created in {demo_dir.resolve()}")
        print("   (Tone clips — for testing pipeline only, NOT for training)")

    except ImportError:
        print("⚠️  soundfile not installed. Skipping demo audio generation.")


if __name__ == "__main__":
    create_directory_structure()
    print_setup_instructions()

    counts = scan_existing_files()
    if counts:
        print("\n📊 Existing files detected:")
        for folder, n in counts.items():
            print(f"   {folder}: {n} .wav files")
    else:
        print("\n⚠️  No audio files found. Please download a dataset using the links above.")

    if "--demo" in sys.argv:
        create_demo_audio()
