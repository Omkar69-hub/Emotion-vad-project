"""
features.py
===========
Acoustic feature extraction for Speech Emotion Recognition.

Extracts a fixed-length feature vector from an audio clip:
  • MFCC (40 coefficients) — mean & std over time
  • Delta MFCC             — mean & std
  • Delta-Delta MFCC       — mean & std
  • ZCR (Zero Crossing Rate)
  • RMS Energy
  • Spectral Centroid
  • Spectral Bandwidth
  • Spectral Rolloff
  • Spectral Contrast (7 bands)
  • Chroma Features (12 bins)

Total default dimensionality: 40*6 + 1 + 1 + 1 + 1 + 1 + 7 + 12 = 264 features
"""

import numpy as np
import librosa
from typing import Optional


# ── Constants ────────────────────────────────────────────────
N_MFCC = 40
N_MELS = 128
HOP_LENGTH = 512
N_FFT = 2048


# ── Core feature extraction ──────────────────────────────────

def extract_mfcc(
    audio: np.ndarray,
    sr: int,
    n_mfcc: int = N_MFCC,
    include_delta: bool = True,
) -> np.ndarray:
    """
    MFCC + optional delta / delta-delta coefficients.

    Returns 1-D array: [mean(mfcc), std(mfcc), mean(Δ), std(Δ), mean(ΔΔ), std(ΔΔ)]
    Length = n_mfcc * (2 if include_delta else 1) * (3 if include_delta else 1)
    """
    mfcc = librosa.feature.mfcc(
        y=audio, sr=sr, n_mfcc=n_mfcc, n_fft=N_FFT, hop_length=HOP_LENGTH
    )

    features = []
    features.extend([np.mean(mfcc, axis=1), np.std(mfcc, axis=1)])

    if include_delta:
        delta_mfcc = librosa.feature.delta(mfcc)
        delta2_mfcc = librosa.feature.delta(mfcc, order=2)
        features.extend([
            np.mean(delta_mfcc, axis=1), np.std(delta_mfcc, axis=1),
            np.mean(delta2_mfcc, axis=1), np.std(delta2_mfcc, axis=1),
        ])

    return np.concatenate(features)


def extract_zcr(audio: np.ndarray, sr: int) -> np.ndarray:
    """Zero-Crossing Rate: mean and standard deviation."""
    zcr = librosa.feature.zero_crossing_rate(audio, hop_length=HOP_LENGTH)
    return np.array([np.mean(zcr), np.std(zcr)])


def extract_rms(audio: np.ndarray) -> np.ndarray:
    """Root Mean Square energy: mean and standard deviation."""
    rms = librosa.feature.rms(y=audio, hop_length=HOP_LENGTH)
    return np.array([np.mean(rms), np.std(rms)])


def extract_spectral_features(audio: np.ndarray, sr: int) -> np.ndarray:
    """
    Spectral descriptors:
      • Centroid (mean, std)
      • Bandwidth (mean, std)
      • Rolloff   (mean, std)
      • Contrast  (mean per band = 7 values)
    """
    centroid  = librosa.feature.spectral_centroid(y=audio, sr=sr, hop_length=HOP_LENGTH)
    bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr, hop_length=HOP_LENGTH)
    rolloff   = librosa.feature.spectral_rolloff(y=audio, sr=sr, hop_length=HOP_LENGTH)
    contrast  = librosa.feature.spectral_contrast(y=audio, sr=sr, hop_length=HOP_LENGTH)

    return np.concatenate([
        [np.mean(centroid),  np.std(centroid)],
        [np.mean(bandwidth), np.std(bandwidth)],
        [np.mean(rolloff),   np.std(rolloff)],
        np.mean(contrast, axis=1),   # 7 bands
    ])


def extract_chroma(audio: np.ndarray, sr: int) -> np.ndarray:
    """Chroma STFT features — 12 pitch classes (mean per class)."""
    chroma = librosa.feature.chroma_stft(
        y=audio, sr=sr, n_fft=N_FFT, hop_length=HOP_LENGTH, n_chroma=12
    )
    return np.array([np.mean(chroma, axis=1), np.std(chroma, axis=1)]).flatten()


def extract_mel_spectrogram(audio: np.ndarray, sr: int) -> np.ndarray:
    """Log-Mel spectrogram mean over time (n_mels values)."""
    mel = librosa.feature.melspectrogram(
        y=audio, sr=sr, n_mels=N_MELS, n_fft=N_FFT, hop_length=HOP_LENGTH
    )
    log_mel = librosa.power_to_db(mel)
    return np.mean(log_mel, axis=1)


# ── Combined feature vector ──────────────────────────────────

def extract_features(
    audio: np.ndarray,
    sr: int,
    include_delta_mfcc: bool = True,
    include_spectral: bool = True,
    include_chroma: bool = True,
    include_mel: bool = False,    # off by default to keep vector smaller
) -> np.ndarray:
    """
    Combine all acoustic features into a single 1-D numpy array.

    Parameters
    ----------
    audio            : np.ndarray  mono float32 waveform
    sr               : int         sample rate
    include_delta_mfcc: bool       include Δ and ΔΔ MFCC
    include_spectral : bool        include spectral descriptors
    include_chroma   : bool        include chroma features
    include_mel      : bool        include log-mel spectrogram mean

    Returns
    -------
    np.ndarray — flat feature vector
    """
    parts = []

    # 1) MFCC (+ delta)
    parts.append(extract_mfcc(audio, sr, include_delta=include_delta_mfcc))

    # 2) ZCR
    parts.append(extract_zcr(audio, sr))

    # 3) RMS
    parts.append(extract_rms(audio))

    # 4) Spectral
    if include_spectral:
        parts.append(extract_spectral_features(audio, sr))

    # 5) Chroma
    if include_chroma:
        parts.append(extract_chroma(audio, sr))

    # 6) Log-Mel (optional)
    if include_mel:
        parts.append(extract_mel_spectrogram(audio, sr))

    return np.concatenate(parts).astype(np.float32)


def feature_names(
    n_mfcc: int = N_MFCC,
    include_delta_mfcc: bool = True,
    include_spectral: bool = True,
    include_chroma: bool = True,
    include_mel: bool = False,
) -> list[str]:
    """
    Generate human-readable column names matching `extract_features()` output.
    Useful when building a Pandas DataFrame.
    """
    names = []

    for stat in ("mean", "std"):
        names += [f"mfcc_{i+1}_{stat}" for i in range(n_mfcc)]

    if include_delta_mfcc:
        for stat in ("mean", "std"):
            names += [f"delta_mfcc_{i+1}_{stat}" for i in range(n_mfcc)]
        for stat in ("mean", "std"):
            names += [f"delta2_mfcc_{i+1}_{stat}" for i in range(n_mfcc)]

    names += ["zcr_mean", "zcr_std", "rms_mean", "rms_std"]

    if include_spectral:
        names += [
            "centroid_mean", "centroid_std",
            "bandwidth_mean", "bandwidth_std",
            "rolloff_mean", "rolloff_std",
        ]
        names += [f"contrast_band_{i+1}" for i in range(7)]

    if include_chroma:
        names += [f"chroma_{i+1}_mean" for i in range(12)]
        names += [f"chroma_{i+1}_std" for i in range(12)]

    if include_mel:
        names += [f"mel_{i+1}" for i in range(N_MELS)]

    return names


# ── CLI ──────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    import librosa as lb

    if len(sys.argv) < 2:
        print("Usage: python features.py <audio.wav>")
        sys.exit(1)

    audio, sr = lb.load(sys.argv[1], sr=16000, mono=True)
    vec = extract_features(audio, sr)
    print(f"Feature vector shape: {vec.shape}")
    print(f"First 10 values: {vec[:10]}")
