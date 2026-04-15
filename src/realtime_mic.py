"""
realtime_mic.py
===============
Real-time microphone emotion detection — terminal-based (no browser/WebRTC needed).

Continuously records short audio chunks from the system microphone,
runs the full emotion recognition pipeline on each chunk, and prints
a live updating emotion dashboard to the terminal.

Requirements
------------
    pip install sounddevice numpy librosa scikit-learn joblib

Usage
-----
    python -m src.realtime_mic
    python -m src.realtime_mic --duration 3 --device 0
    python -m src.realtime_mic --list_devices
"""

from __future__ import annotations
import sys
import argparse
import time
import threading
import queue
import logging
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.predict import EmotionPredictor
from src.preprocess import normalize_audio
from src.vad import apply_vad

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────
MODEL_PATH   = Path(__file__).parent.parent / "models" / "emotion_model.pkl"
ENCODER_PATH = Path(__file__).parent.parent / "models" / "label_encoder.pkl"

EMOTION_COLORS_ANSI = {
    "angry":     "\033[91m",   # bright red
    "happy":     "\033[93m",   # bright yellow
    "sad":       "\033[94m",   # bright blue
    "fearful":   "\033[95m",   # bright magenta
    "disgust":   "\033[92m",   # bright green
    "neutral":   "\033[97m",   # bright white
    "surprised": "\033[96m",   # bright cyan
}
EMOTION_EMOJI = {
    "angry": "😠", "happy": "😄", "sad": "😢", "fearful": "😨",
    "disgust": "🤢", "neutral": "😐", "surprised": "😲",
}
RESET = "\033[0m"
BOLD  = "\033[1m"


# ── Audio streaming ──────────────────────────────────────────

class MicrophoneStream:
    """
    Continuously captures audio from the default (or specified) input device
    and places chunks into a thread-safe queue.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        chunk_duration: float = 3.0,
        device: int | None = None,
    ):
        self.sample_rate    = sample_rate
        self.chunk_samples  = int(sample_rate * chunk_duration)
        self.device         = device
        self.audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=5)
        self._stream        = None
        self._buffer        = np.zeros(0, dtype=np.float32)
        self._lock          = threading.Lock()

    def _callback(self, indata, frames, time_info, status):
        """sounddevice callback — called for every incoming audio block."""
        if status:
            pass  # ignore minor status warnings (input overflow, etc.)
        flat = indata[:, 0].astype(np.float32)
        with self._lock:
            self._buffer = np.concatenate([self._buffer, flat])
            while len(self._buffer) >= self.chunk_samples:
                chunk = self._buffer[:self.chunk_samples].copy()
                self._buffer = self._buffer[self.chunk_samples:]
                try:
                    self.audio_queue.put_nowait(chunk)
                except queue.Full:
                    pass  # drop if downstream can't keep up

    def start(self):
        try:
            import sounddevice as sd
        except ImportError:
            raise ImportError(
                "sounddevice not installed. Run: pip install sounddevice"
            )

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=1024,
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self):
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()

    def get_chunk(self, timeout: float = 5.0) -> np.ndarray | None:
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None


# ── Terminal dashboard ────────────────────────────────────────

def render_dashboard(result: dict, chunk_num: int, latency_ms: float):
    """Print a rich ANSI terminal dashboard for the current prediction."""
    emotion    = result["emotion"]
    confidence = result["confidence"]
    all_probs  = result["all_probs"]
    color      = EMOTION_COLORS_ANSI.get(emotion, "")
    emoji      = EMOTION_EMOJI.get(emotion, "🎙️")

    # Clear previous output (move cursor up N lines)
    if chunk_num > 1:
        lines = 4 + len(all_probs) + 1
        sys.stdout.write(f"\033[{lines}A\033[J")

    # Header
    print(f"\n{BOLD}{'─'*52}{RESET}")
    print(f"  🎙️  Real-Time Emotion Detection  │  Chunk #{chunk_num:04d}  │  {latency_ms:.0f}ms")
    print(f"{'─'*52}{RESET}")

    # Primary result
    bar_len = int(confidence * 30)
    bar = "█" * bar_len + "░" * (30 - bar_len)
    print(f"\n  {color}{BOLD}{emoji}  {emotion.upper():<12}{RESET}  {color}{bar}{RESET}  {confidence*100:.1f}%\n")

    # All probabilities
    sorted_probs = sorted(all_probs.items(), key=lambda x: -x[1])
    for emo, prob in sorted_probs:
        c     = EMOTION_COLORS_ANSI.get(emo, "")
        em    = EMOTION_EMOJI.get(emo, "")
        mini  = "▪" * int(prob * 20)
        print(f"  {c}{em} {emo:<12}{RESET} {mini:<20} {prob*100:5.1f}%")

    sys.stdout.flush()


# ── Main loop ────────────────────────────────────────────────

def run_realtime(
    sample_rate: int = 16000,
    chunk_duration: float = 3.0,
    device: int | None = None,
    vad_method: str = "auto",
    max_chunks: int | None = None,
):
    """
    Main real-time loop:
      1. Capture microphone chunk
      2. Normalize + VAD
      3. Predict emotion
      4. Render dashboard

    Parameters
    ----------
    sample_rate    : int     audio sample rate
    chunk_duration : float   seconds per analysis window
    device         : int     sounddevice input device index (None = default)
    vad_method     : str     VAD strategy
    max_chunks     : int     stop after this many chunks (None = infinite)
    """
    if not MODEL_PATH.exists():
        print(
            f"\n⚠️  Model not found at {MODEL_PATH}\n"
            "Please run training first:\n\n"
            "    python -m src.train --data_dir data/raw_audio\n"
        )
        sys.exit(1)

    predictor = EmotionPredictor(str(MODEL_PATH), str(ENCODER_PATH))
    mic = MicrophoneStream(sample_rate=sample_rate, chunk_duration=chunk_duration, device=device)

    print(f"\n{BOLD}🎤 Starting real-time emotion detection...{RESET}")
    print(f"   Sample rate  : {sample_rate} Hz")
    print(f"   Chunk size   : {chunk_duration}s")
    print(f"   VAD method   : {vad_method}")
    print(f"   Device index : {'default' if device is None else device}")
    print(f"\n   {BOLD}Speak into your microphone. Press Ctrl+C to stop.{RESET}\n")

    mic.start()
    chunk_num = 0

    try:
        while True:
            chunk = mic.get_chunk(timeout=chunk_duration + 2)
            if chunk is None:
                continue

            chunk_num += 1
            t0 = time.perf_counter()

            # Preprocess
            audio = normalize_audio(chunk)
            audio = apply_vad(audio, sample_rate, method=vad_method)

            # Predict
            result = predictor.predict_from_audio(audio, sample_rate, vad_method="energy")
            latency_ms = (time.perf_counter() - t0) * 1000

            # Render
            render_dashboard(result, chunk_num, latency_ms)

            if max_chunks and chunk_num >= max_chunks:
                break

    except KeyboardInterrupt:
        print(f"\n\n{BOLD}⏹  Detection stopped.{RESET}\n")
    finally:
        mic.stop()


# ── Device listing ────────────────────────────────────────────

def list_audio_devices():
    try:
        import sounddevice as sd
        print("\n📋 Available Audio Input Devices:\n")
        for i, dev in enumerate(sd.query_devices()):
            if dev["max_input_channels"] > 0:
                print(f"  [{i:2d}]  {dev['name']:<40}  {int(dev['default_samplerate'])} Hz")
        print()
    except ImportError:
        print("sounddevice not installed. Run: pip install sounddevice")


# ── CLI ──────────────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="Real-time microphone emotion recognition.")
    p.add_argument("--duration",      type=float, default=3.0,  help="Chunk duration in seconds")
    p.add_argument("--sr",            type=int,   default=16000, help="Sample rate")
    p.add_argument("--device",        type=int,   default=None,  help="Input device index")
    p.add_argument("--vad",           default="auto", choices=["auto","energy","webrtc"])
    p.add_argument("--max_chunks",    type=int,   default=None,  help="Stop after N chunks")
    p.add_argument("--list_devices",  action="store_true",       help="List audio devices and exit")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if args.list_devices:
        list_audio_devices()
        sys.exit(0)

    run_realtime(
        sample_rate=args.sr,
        chunk_duration=args.duration,
        device=args.device,
        vad_method=args.vad,
        max_chunks=args.max_chunks,
    )
