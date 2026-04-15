"""
test_pipeline.py
================
Unit tests for each module in the SpeechEmo AI pipeline.

Run
---
    pytest tests/test_pipeline.py -v
    pytest tests/test_pipeline.py -v --tb=short
"""

import sys
import pytest
import numpy as np
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


# ─────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def sample_audio() -> tuple[np.ndarray, int]:
    """Generate a short synthetic speech-like signal (440 Hz tone, 3s)."""
    sr    = 16000
    t     = np.linspace(0, 3.0, int(sr * 3.0))
    # Mix of harmonics to resemble voiced speech
    audio = (
        0.5 * np.sin(2 * np.pi * 440 * t) +
        0.3 * np.sin(2 * np.pi * 880 * t) +
        0.2 * np.sin(2 * np.pi * 220 * t) +
        0.02 * np.random.randn(len(t))
    ).astype(np.float32)
    return audio, sr


@pytest.fixture(scope="session")
def tmp_wav(tmp_path_factory, sample_audio) -> str:
    """Write synthetic audio to a temporary .wav file."""
    import soundfile as sf
    audio, sr = sample_audio
    path = tmp_path_factory.mktemp("audio") / "test.wav"
    sf.write(str(path), audio, sr, subtype="PCM_16")
    return str(path)


# ─────────────────────────────────────────────────────────────
# 1. Preprocessing tests
# ─────────────────────────────────────────────────────────────

class TestPreprocess:
    def test_load_audio_returns_correct_sr(self, tmp_wav):
        from src.preprocess import load_audio
        audio, sr = load_audio(tmp_wav, sr=16000)
        assert sr == 16000
        assert isinstance(audio, np.ndarray)
        assert audio.dtype == np.float32

    def test_normalize_range(self, sample_audio):
        from src.preprocess import normalize_audio
        audio, _ = sample_audio
        norm = normalize_audio(audio)
        assert np.max(np.abs(norm)) <= 1.0 + 1e-6

    def test_normalize_silent(self):
        from src.preprocess import normalize_audio
        silence = np.zeros(1000, dtype=np.float32)
        out = normalize_audio(silence)
        assert np.allclose(out, 0.0)

    def test_pad_or_trim_shorter(self, sample_audio):
        from src.preprocess import pad_or_trim
        audio, sr = sample_audio
        short_audio = audio[:sr]          # 1 second
        padded = pad_or_trim(short_audio, sr, duration=3.0)
        assert len(padded) == sr * 3

    def test_pad_or_trim_longer(self, sample_audio):
        from src.preprocess import pad_or_trim
        audio, sr = sample_audio
        long_audio = np.tile(audio, 3)    # 9 seconds
        trimmed = pad_or_trim(long_audio, sr, duration=3.0)
        assert len(trimmed) == sr * 3

    def test_full_pipeline_shape(self, tmp_wav):
        from src.preprocess import preprocess_audio
        audio, sr = preprocess_audio(tmp_wav)
        assert audio.ndim == 1
        assert len(audio) == sr * 3       # default CLIP_LENGTH_SEC=3

    def test_file_not_found(self):
        from src.preprocess import load_audio
        with pytest.raises(FileNotFoundError):
            load_audio("nonexistent_file.wav")


# ─────────────────────────────────────────────────────────────
# 2. VAD tests
# ─────────────────────────────────────────────────────────────

class TestVAD:
    def test_energy_vad_returns_audio(self, sample_audio):
        from src.vad import energy_vad
        audio, sr = sample_audio
        result = energy_vad(audio, sr)
        assert isinstance(result, np.ndarray)
        assert result.dtype == np.float32
        assert len(result) > 0

    def test_energy_vad_silent_input(self):
        from src.vad import energy_vad
        silence = np.zeros(16000 * 3, dtype=np.float32)
        result = energy_vad(silence, 16000)
        # Should fall back to returning original
        assert len(result) > 0

    def test_apply_vad_energy_method(self, sample_audio):
        from src.vad import apply_vad
        audio, sr = sample_audio
        out = apply_vad(audio, sr, method="energy")
        assert isinstance(out, np.ndarray)
        assert len(out) > 0

    def test_apply_vad_auto_method(self, sample_audio):
        from src.vad import apply_vad
        audio, sr = sample_audio
        out = apply_vad(audio, sr, method="auto")
        assert isinstance(out, np.ndarray)

    def test_vad_does_not_expand_signal(self, sample_audio):
        """VAD should never return more samples than the input."""
        from src.vad import apply_vad
        audio, sr = sample_audio
        out = apply_vad(audio, sr, method="energy")
        assert len(out) <= len(audio)


# ─────────────────────────────────────────────────────────────
# 3. Feature extraction tests
# ─────────────────────────────────────────────────────────────

class TestFeatures:
    def test_extract_features_is_1d(self, sample_audio):
        from src.features import extract_features
        audio, sr = sample_audio
        feat = extract_features(audio, sr)
        assert feat.ndim == 1

    def test_extract_features_no_nan(self, sample_audio):
        from src.features import extract_features
        audio, sr = sample_audio
        feat = extract_features(audio, sr)
        assert not np.any(np.isnan(feat)), "Feature vector contains NaN values"
        assert not np.any(np.isinf(feat)), "Feature vector contains Inf values"

    def test_extract_features_consistent_shape(self, sample_audio):
        """Two calls on the same input must produce the same shape."""
        from src.features import extract_features
        audio, sr = sample_audio
        feat1 = extract_features(audio, sr)
        feat2 = extract_features(audio, sr)
        assert feat1.shape == feat2.shape

    def test_extract_mfcc_shape(self, sample_audio):
        from src.features import extract_mfcc
        audio, sr = sample_audio
        mfcc = extract_mfcc(audio, sr, n_mfcc=40, include_delta=True)
        # 40 × 6 stats (mean+std for mfcc, delta, delta2)
        assert mfcc.shape == (40 * 6,)

    def test_extract_zcr(self, sample_audio):
        from src.features import extract_zcr
        audio, sr = sample_audio
        zcr = extract_zcr(audio, sr)
        assert zcr.shape == (2,)    # mean, std
        assert zcr[0] >= 0          # ZCR is always non-negative

    def test_extract_rms(self, sample_audio):
        from src.features import extract_rms
        audio, sr = sample_audio
        rms = extract_rms(audio)
        assert rms.shape == (2,)
        assert rms[0] >= 0

    def test_feature_names_length_matches(self, sample_audio):
        from src.features import extract_features, feature_names
        audio, sr = sample_audio
        feat  = extract_features(audio, sr)
        names = feature_names()
        assert len(feat) == len(names), (
            f"Feature vector length {len(feat)} != names count {len(names)}"
        )


# ─────────────────────────────────────────────────────────────
# 4. Augmentation tests
# ─────────────────────────────────────────────────────────────

class TestAugment:
    def test_add_noise_shape(self, sample_audio):
        from src.augment import add_noise
        audio, _ = sample_audio
        noisy = add_noise(audio)
        assert noisy.shape == audio.shape

    def test_add_noise_different_from_original(self, sample_audio):
        from src.augment import add_noise
        audio, _ = sample_audio
        noisy = add_noise(audio, noise_factor=0.05)
        assert not np.allclose(noisy, audio)

    def test_pitch_shift_shape(self, sample_audio):
        from src.augment import pitch_shift
        audio, sr = sample_audio
        shifted = pitch_shift(audio, sr, n_steps=2.0)
        assert shifted.shape == audio.shape

    def test_time_stretch_length(self, sample_audio):
        from src.augment import time_stretch
        audio, _ = sample_audio
        # Stretch at rate 1.0 should be essentially same length
        stretched = time_stretch(audio, rate=1.0)
        assert abs(len(stretched) - len(audio)) < 512  # small tolerance

    def test_generate_augmented_samples_count(self, sample_audio):
        from src.augment import generate_augmented_samples
        audio, sr = sample_audio
        samples = generate_augmented_samples(audio, sr, n_augments=4)
        assert len(samples) == 4
        for s in samples:
            assert isinstance(s, np.ndarray)

    def test_augment_audio_returns_float32(self, sample_audio):
        from src.augment import augment_audio
        audio, sr = sample_audio
        aug = augment_audio(audio, sr)
        assert aug.dtype == np.float32


# ─────────────────────────────────────────────────────────────
# 5. Label parsing tests (train.py)
# ─────────────────────────────────────────────────────────────

class TestLabelParsing:
    def test_ravdess_happy(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("03-01-03-01-02-01-12.wav") == "happy"

    def test_ravdess_angry(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("03-01-05-01-01-01-01.wav") == "angry"

    def test_ravdess_fearful(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("03-01-06-01-02-01-12.wav") == "fearful"

    def test_tess_happy(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("OAF_happy_012.wav") == "happy"

    def test_tess_disgust(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("YAF_disgust_05.wav") == "disgust"

    def test_savee_angry(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("DC_a01.wav") == "angry"

    def test_savee_surprised(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("DC_su01.wav") == "surprised"

    def test_generic_emotion_in_name(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("some_neutral_recording.wav") == "neutral"

    def test_unrecognised_file(self):
        from src.train import parse_emotion_label
        assert parse_emotion_label("unknown_xyz_123.wav") is None


# ─────────────────────────────────────────────────────────────
# 6. Integration test (end-to-end on synthetic audio)
# ─────────────────────────────────────────────────────────────

class TestEndToEnd:
    def test_full_feature_pipeline(self, tmp_wav):
        """preprocess → VAD → extract_features should produce a clean vector."""
        from src.preprocess import preprocess_audio
        from src.vad import apply_vad
        from src.features import extract_features

        audio, sr = preprocess_audio(tmp_wav)
        audio_vad = apply_vad(audio, sr, method="energy")
        feat = extract_features(audio_vad, sr)

        assert feat.ndim == 1
        assert not np.any(np.isnan(feat))
        assert not np.any(np.isinf(feat))
        assert len(feat) > 0
