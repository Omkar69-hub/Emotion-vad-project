"""
vad.py
======
Voice Activity Detection (VAD) module.

Two strategies are provided:
  1. Energy-based VAD  — fast, no extra deps
  2. WebRTCVAD         — high-quality, uses Google's WebRTC VAD library

The public function `apply_vad()` chooses automatically based on what is
installed.
"""

import numpy as np
import struct
import logging

logger = logging.getLogger(__name__)

# ── Constants ───────────────────────────────────────────────
WEBRTC_SUPPORTED_SR = {8000, 16000, 32000, 48000}
WEBRTC_FRAME_MS = 30          # ms — 10, 20, or 30 are valid for webrtcvad
ENERGY_THRESHOLD_DB = -40     # dB below peak → silence


# ── Energy-based VAD (always available) ─────────────────────

def energy_vad(
    audio: np.ndarray,
    sr: int,
    frame_ms: int = 30,
    threshold_db: float = ENERGY_THRESHOLD_DB,
    min_speech_duration_ms: int = 200,
) -> np.ndarray:
    """
    Remove silence using a simple RMS energy threshold.

    Parameters
    ----------
    audio                 : np.ndarray  mono float32 waveform
    sr                    : int         sample rate
    frame_ms              : int         analysis frame length in ms
    threshold_db          : float       energy cutoff (dB relative to peak RMS)
    min_speech_duration_ms: int         minimum run of speech frames to keep

    Returns
    -------
    np.ndarray — waveform with silent frames removed
    """
    frame_samples = int(sr * frame_ms / 1000)
    frames = _frame_signal(audio, frame_samples)

    # RMS per frame → dB
    rms = np.array([np.sqrt(np.mean(f ** 2) + 1e-10) for f in frames])
    peak_rms = np.max(rms)
    rms_db = 20 * np.log10(rms / (peak_rms + 1e-10))

    # Binary speech mask
    is_speech = rms_db > threshold_db

    # Remove isolated short speech bursts (noise spikes)
    min_frames = max(1, int(min_speech_duration_ms / frame_ms))
    is_speech = _remove_short_segments(is_speech, min_frames)

    # Concatenate speech frames
    speech_frames = [frames[i] for i, s in enumerate(is_speech) if s]

    if not speech_frames:
        logger.warning("[VAD] No speech detected — returning original audio.")
        return audio

    return np.concatenate(speech_frames).astype(np.float32)


# ── WebRTCVAD (optional, high-quality) ──────────────────────

def webrtc_vad(
    audio: np.ndarray,
    sr: int,
    aggressiveness: int = 2,
    frame_ms: int = WEBRTC_FRAME_MS,
    padding_ms: int = 300,
) -> np.ndarray:
    """
    Remove silence using Google's WebRTC VAD (webrtcvad library).

    Parameters
    ----------
    audio          : np.ndarray  mono float32 waveform  (will be converted to int16)
    sr             : int         sample rate — must be in {8000,16000,32000,48000}
    aggressiveness : int         0 (least) … 3 (most aggressive filtering)
    frame_ms       : int         frame duration in ms (10, 20, or 30)
    padding_ms     : int         padding added around speech segments (ms)

    Returns
    -------
    np.ndarray — concatenated speech regions (float32)
    """
    try:
        import webrtcvad  # type: ignore
    except ImportError:
        logger.warning("[VAD] webrtcvad not installed — falling back to energy VAD.")
        return energy_vad(audio, sr)

    if sr not in WEBRTC_SUPPORTED_SR:
        raise ValueError(
            f"[VAD] webrtcvad requires SR in {WEBRTC_SUPPORTED_SR}, got {sr}."
        )

    vad = webrtcvad.Vad(aggressiveness)
    frame_samples = int(sr * frame_ms / 1000)
    frames = _frame_signal(audio, frame_samples)

    # Convert float32 → int16 PCM for webrtcvad
    pcm_frames = [_float_to_pcm(f) for f in frames]

    # Classify each frame
    is_speech = []
    for pcm_frame in pcm_frames:
        try:
            is_speech.append(vad.is_speech(pcm_frame, sr))
        except Exception:
            is_speech.append(False)

    # Pad around detected speech
    padding_frames = max(1, int(padding_ms / frame_ms))
    is_speech_padded = _apply_padding(is_speech, padding_frames)

    speech_frames = [frames[i] for i, s in enumerate(is_speech_padded) if s]

    if not speech_frames:
        logger.warning("[VAD] WebRTC VAD detected no speech — returning original.")
        return audio

    return np.concatenate(speech_frames).astype(np.float32)


# ── Unified public interface ─────────────────────────────────

def apply_vad(
    audio: np.ndarray,
    sr: int,
    method: str = "auto",
    aggressiveness: int = 2,
) -> np.ndarray:
    """
    Apply Voice Activity Detection to strip silent regions.

    Parameters
    ----------
    audio          : np.ndarray  mono float32 waveform
    sr             : int         sample rate
    method         : str         'webrtc' | 'energy' | 'auto'
                                 'auto' tries webrtcvad first, falls back to energy
    aggressiveness : int         webrtcvad aggressiveness (0‒3)

    Returns
    -------
    np.ndarray — waveform with silence removed
    """
    if method == "energy":
        return energy_vad(audio, sr)

    if method == "webrtc":
        return webrtc_vad(audio, sr, aggressiveness=aggressiveness)

    # 'auto': try WebRTC if SR is supported and lib is available
    if sr in WEBRTC_SUPPORTED_SR:
        try:
            return webrtc_vad(audio, sr, aggressiveness=aggressiveness)
        except Exception as exc:
            logger.info(f"[VAD] WebRTC failed ({exc}); using energy VAD.")

    return energy_vad(audio, sr)


# ── Internal helpers ─────────────────────────────────────────

def _frame_signal(audio: np.ndarray, frame_samples: int) -> list[np.ndarray]:
    """Split into non-overlapping frames; last partial frame is zero-padded."""
    frames = []
    for start in range(0, len(audio), frame_samples):
        frame = audio[start: start + frame_samples]
        if len(frame) < frame_samples:
            frame = np.pad(frame, (0, frame_samples - len(frame)))
        frames.append(frame)
    return frames


def _float_to_pcm(frame: np.ndarray) -> bytes:
    """Convert float32 frame to int16 little-endian PCM bytes."""
    frame_int16 = np.clip(frame * 32768.0, -32768, 32767).astype(np.int16)
    return struct.pack(f"{len(frame_int16)}h", *frame_int16)


def _remove_short_segments(mask: list[bool], min_frames: int) -> list[bool]:
    """Zero out runs of True that are shorter than `min_frames`."""
    mask = list(mask)
    i, n = 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            if (j - i) < min_frames:
                for k in range(i, j):
                    mask[k] = False
            i = j
        else:
            i += 1
    return mask


def _apply_padding(mask: list[bool], pad_frames: int) -> list[bool]:
    """Expand True regions by `pad_frames` on each side."""
    result = list(mask)
    n = len(mask)
    for i, v in enumerate(mask):
        if v:
            lo = max(0, i - pad_frames)
            hi = min(n, i + pad_frames + 1)
            for k in range(lo, hi):
                result[k] = True
    return result


# ── CLI ──────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    import soundfile as sf

    if len(sys.argv) < 3:
        print("Usage: python vad.py <input.wav> <output.wav>")
        sys.exit(1)

    import librosa
    audio, sr = librosa.load(sys.argv[1], sr=16000, mono=True)
    speech = apply_vad(audio, sr)
    sf.write(sys.argv[2], speech, sr, subtype="PCM_16")
    original_dur = len(audio) / sr
    speech_dur   = len(speech) / sr
    print(f"[VAD] {original_dur:.2f}s → {speech_dur:.2f}s speech retained "
          f"({100*speech_dur/original_dur:.1f}%)")
