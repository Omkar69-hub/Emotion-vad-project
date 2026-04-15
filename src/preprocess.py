"""
preprocess.py
=============
Audio preprocessing pipeline:
  - Load audio with librosa
  - Normalize amplitude
  - Apply basic noise reduction via spectral gating
  - Resample to a target sample rate
"""

import numpy as np
import librosa
import soundfile as sf
import os
from pathlib import Path


# ── Constants ───────────────────────────────────────────────
TARGET_SR = 16000          # 16 kHz — optimal for speech models
CLIP_LENGTH_SEC = 3        # Maximum clip length (seconds) used during training


# ── Public API ──────────────────────────────────────────────

def load_audio(file_path: str, sr: int = TARGET_SR) -> tuple[np.ndarray, int]:
    """
    Load an audio file and resample to `sr`.

    Parameters
    ----------
    file_path : str
        Path to the .wav (or other librosa-supported) file.
    sr : int
        Target sample rate.

    Returns
    -------
    audio : np.ndarray  — mono waveform, float32 in [-1, 1]
    sr    : int         — actual sample rate after resampling
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    audio, sr_orig = librosa.load(file_path, sr=None, mono=True)

    if sr_orig != sr:
        audio = librosa.resample(audio, orig_sr=sr_orig, target_sr=sr)

    return audio, sr


def normalize_audio(audio: np.ndarray) -> np.ndarray:
    """
    Peak-normalize the waveform so that the maximum absolute value is 1.0.
    Avoids division by zero if the signal is silent.
    """
    peak = np.max(np.abs(audio))
    if peak > 1e-6:
        audio = audio / peak
    return audio


def reduce_noise(audio: np.ndarray, sr: int, noise_reduce_factor: float = 0.02) -> np.ndarray:
    """
    Lightweight spectral-subtraction noise reduction.

    A short initial segment (assumed to be noise/silence) is used to estimate
    the noise floor; its average magnitude spectrum is subtracted from the
    full spectrogram.

    Parameters
    ----------
    audio              : np.ndarray  raw waveform
    sr                 : int         sample rate
    noise_reduce_factor: float       fraction of the signal used as noise reference
    """
    # Compute STFT
    stft = librosa.stft(audio)
    magnitude, phase = np.abs(stft), np.angle(stft)

    # Estimate noise floor from first `noise_reduce_factor` of the signal
    noise_len = max(1, int(magnitude.shape[1] * noise_reduce_factor))
    noise_profile = np.mean(magnitude[:, :noise_len], axis=1, keepdims=True)

    # Spectral subtraction with flooring at zero
    denoised_magnitude = np.maximum(magnitude - noise_profile, 0)

    # Reconstruct waveform
    stft_denoised = denoised_magnitude * np.exp(1j * phase)
    audio_denoised = librosa.istft(stft_denoised, length=len(audio))

    return audio_denoised.astype(np.float32)


def pad_or_trim(audio: np.ndarray, sr: int, duration: float = CLIP_LENGTH_SEC) -> np.ndarray:
    """
    Ensures a fixed-length output by padding (zero) or trimming.

    Parameters
    ----------
    audio    : np.ndarray  waveform
    sr       : int         sample rate
    duration : float       desired length in seconds
    """
    target_len = int(sr * duration)
    if len(audio) < target_len:
        audio = np.pad(audio, (0, target_len - len(audio)))
    else:
        audio = audio[:target_len]
    return audio


def preprocess_audio(
    file_path: str,
    sr: int = TARGET_SR,
    apply_noise_reduction: bool = True,
    fixed_length: bool = True,
    duration: float = CLIP_LENGTH_SEC,
) -> tuple[np.ndarray, int]:
    """
    Full preprocessing pipeline: load → normalize → denoise → pad/trim.

    Returns
    -------
    audio : np.ndarray  preprocessed mono waveform
    sr    : int         sample rate
    """
    audio, sr = load_audio(file_path, sr=sr)
    audio = normalize_audio(audio)

    if apply_noise_reduction:
        audio = reduce_noise(audio, sr)

    if fixed_length:
        audio = pad_or_trim(audio, sr, duration)

    return audio, sr


def save_audio(audio: np.ndarray, sr: int, output_path: str) -> None:
    """Save processed audio to disk as a 16-bit WAV."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    sf.write(output_path, audio, sr, subtype="PCM_16")
    print(f"[preprocess] Saved: {output_path}")


# ── CLI helper ──────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python preprocess.py <input.wav> <output.wav>")
        sys.exit(1)

    inp, out = sys.argv[1], sys.argv[2]
    audio, sr = preprocess_audio(inp)
    save_audio(audio, sr, out)
    print(f"[preprocess] Done! SR={sr}, samples={len(audio)}")
