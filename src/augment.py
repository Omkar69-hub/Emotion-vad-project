"""
augment.py
==========
Data augmentation techniques for audio waveforms.

Available transforms:
  • add_noise    — Gaussian white noise
  • pitch_shift  — shift pitch up/down by n semitones
  • time_stretch — speed up / slow down without changing pitch
  • combined     — random combination of the above

Used during dataset building to artificially expand the training set,
especially for under-represented emotion classes.
"""

import numpy as np
import librosa
import random


# ── Individual transforms ────────────────────────────────────

def add_noise(audio: np.ndarray, noise_factor: float = 0.005) -> np.ndarray:
    """
    Add Gaussian white noise.

    Parameters
    ----------
    audio        : np.ndarray  float32 waveform
    noise_factor : float       noise amplitude relative to signal
    """
    noise = np.random.randn(len(audio)).astype(np.float32)
    return (audio + noise_factor * noise).astype(np.float32)


def pitch_shift(audio: np.ndarray, sr: int, n_steps: float = 2.0) -> np.ndarray:
    """
    Shift pitch by `n_steps` semitones (positive = up, negative = down).
    """
    return librosa.effects.pitch_shift(audio, sr=sr, n_steps=n_steps).astype(np.float32)


def time_stretch(audio: np.ndarray, rate: float = 1.1) -> np.ndarray:
    """
    Stretch / compress time without affecting pitch.

    Parameters
    ----------
    rate : float  >1 speeds up, <1 slows down
    """
    return librosa.effects.time_stretch(audio, rate=rate).astype(np.float32)


def shift_time(audio: np.ndarray, shift_max: float = 0.2) -> np.ndarray:
    """
    Roll the waveform (circular shift) by a random fraction of its length.

    Parameters
    ----------
    shift_max : float  maximum shift as a fraction of total length
    """
    shift = int(len(audio) * random.uniform(-shift_max, shift_max))
    return np.roll(audio, shift).astype(np.float32)


# ── Combined / random augmentation ──────────────────────────

def augment_audio(
    audio: np.ndarray,
    sr: int,
    noise: bool = True,
    pitch: bool = True,
    stretch: bool = True,
    time_shift: bool = True,
    noise_factor: float = 0.005,
    pitch_steps: float = 2.0,
    stretch_rate: float = 1.1,
) -> np.ndarray:
    """
    Apply a random combination of augmentations.

    Each enabled augmentation is applied independently with 50% probability
    so the output is varied on each call.
    """
    aug = audio.copy()

    if noise and random.random() < 0.5:
        aug = add_noise(aug, noise_factor)

    if pitch and random.random() < 0.5:
        steps = random.uniform(-pitch_steps, pitch_steps)
        aug = pitch_shift(aug, sr, n_steps=steps)

    if stretch and random.random() < 0.5:
        rate = random.uniform(0.9, 1.1)
        aug = time_stretch(aug, rate)

    if time_shift and random.random() < 0.5:
        aug = shift_time(aug)

    return aug


def generate_augmented_samples(
    audio: np.ndarray,
    sr: int,
    n_augments: int = 3,
) -> list[np.ndarray]:
    """
    Generate `n_augments` augmented versions of an audio clip.

    Returns
    -------
    list of np.ndarray  — each element is a new augmented waveform
    """
    return [augment_audio(audio, sr) for _ in range(n_augments)]
