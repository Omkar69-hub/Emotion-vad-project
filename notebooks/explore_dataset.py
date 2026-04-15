"""
explore_dataset.py
==================
Exploratory Data Analysis script for the emotion speech dataset.

Generates visualisations:
  • Emotion class distribution
  • Sample audio waveforms per emotion
  • MFCC heatmaps per emotion
  • Feature correlation matrix
  • Audio duration distribution

Run
---
    python notebooks/explore_dataset.py
    python notebooks/explore_dataset.py --data_dir data/raw_audio --output reports/eda
"""

import sys
import argparse
import logging
from pathlib import Path
from collections import Counter

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
import librosa
import librosa.display
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.train import parse_emotion_label, CANONICAL_EMOTIONS
from src.preprocess import preprocess_audio
from src.features import extract_features, feature_names

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ── Styling ───────────────────────────────────────────────────
PALETTE = {
    "angry":     "#FF4B4B", "happy":    "#FFD700",
    "sad":       "#4B91FF", "fearful":  "#A855F7",
    "disgust":   "#22C55E", "neutral":  "#94A3B8",
    "surprised": "#FB923C",
}
sns.set_theme(style="darkgrid")
plt.rcParams.update({
    "figure.facecolor": "#0f0c29", "axes.facecolor": "#1e1b4b",
    "text.color": "#e2e8f0",       "axes.labelcolor": "#e2e8f0",
    "xtick.color": "#94A3B8",      "ytick.color": "#94A3B8",
    "grid.color":  "#2d2a5e",      "axes.titlecolor": "#e2e8f0",
})


def scan_dataset(data_dir: str) -> pd.DataFrame:
    """Walk data_dir and build a DataFrame of (file, label, duration_sec)."""
    records = []
    for fp in Path(data_dir).rglob("*.wav"):
        label = parse_emotion_label(str(fp))
        if label not in CANONICAL_EMOTIONS:
            continue
        try:
            dur = librosa.get_duration(path=str(fp))
        except Exception:
            dur = 0.0
        records.append({"file": str(fp), "emotion": label, "duration": dur})
    return pd.DataFrame(records)


def plot_class_distribution(df: pd.DataFrame, output_path: str):
    counts = df["emotion"].value_counts()

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Bar chart
    ax = axes[0]
    colors = [PALETTE.get(e, "#667eea") for e in counts.index]
    bars = ax.bar(counts.index, counts.values, color=colors, alpha=0.88, edgecolor="none")
    for bar, n in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 5,
                str(n), ha="center", va="bottom", fontsize=10, color="#e2e8f0")
    ax.set_title("Emotion Class Distribution", fontsize=14)
    ax.set_xlabel("Emotion")
    ax.set_ylabel("Number of Samples")
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")

    # Pie chart
    ax2 = axes[1]
    wedge_colors = [PALETTE.get(e, "#667eea") for e in counts.index]
    ax2.pie(counts.values, labels=[e.capitalize() for e in counts.index],
            colors=wedge_colors, autopct="%1.1f%%", startangle=90,
            textprops={"color": "#e2e8f0"})
    ax2.set_title("Class Proportions", fontsize=14)

    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Class distribution saved → {output_path}")


def plot_duration_distribution(df: pd.DataFrame, output_path: str):
    fig, ax = plt.subplots(figsize=(10, 4))
    for emo in CANONICAL_EMOTIONS:
        sub = df[df["emotion"] == emo]["duration"]
        if len(sub) == 0:
            continue
        ax.hist(sub, bins=30, alpha=0.55, label=emo.capitalize(),
                color=PALETTE.get(emo, "#667eea"), edgecolor="none")

    ax.set_xlabel("Duration (seconds)")
    ax.set_ylabel("Count")
    ax.set_title("Audio Duration Distribution by Emotion")
    ax.legend(frameon=False, fontsize=9)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Duration distribution saved → {output_path}")


def plot_sample_waveforms(df: pd.DataFrame, output_path: str):
    """Pick one sample per emotion and plot waveforms."""
    emotions = df["emotion"].unique()
    n = len(emotions)
    fig, axes = plt.subplots(n, 1, figsize=(12, 2.2 * n), sharex=False)
    if n == 1:
        axes = [axes]

    for ax, emo in zip(axes, sorted(emotions)):
        row = df[df["emotion"] == emo].iloc[0]
        try:
            audio, sr = librosa.load(row["file"], sr=16000, mono=True, duration=4.0)
            t = np.linspace(0, len(audio) / sr, len(audio))
            step = max(1, len(audio) // 3000)
            color = PALETTE.get(emo, "#667eea")
            ax.fill_between(t[::step], audio[::step], alpha=0.7, color=color)
            ax.plot(t[::step], audio[::step], lw=0.5, color=color)
            ax.set_ylabel(emo.capitalize(), fontsize=10)
            ax.set_ylim(-1, 1)
        except Exception:
            ax.set_ylabel(emo.capitalize(), fontsize=10)

    axes[-1].set_xlabel("Time (s)")
    fig.suptitle("Sample Waveforms per Emotion", fontsize=14, y=1.01)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Waveform samples saved → {output_path}")


def plot_mfcc_comparison(df: pd.DataFrame, output_path: str):
    """MFCC heatmap for one sample from each emotion."""
    emotions = sorted(df["emotion"].unique())
    n  = len(emotions)
    nc = min(n, 4)
    nr = (n + nc - 1) // nc
    fig, axes = plt.subplots(nr, nc, figsize=(5 * nc, 3.5 * nr))
    axes = np.array(axes).flatten()

    for i, emo in enumerate(emotions):
        row = df[df["emotion"] == emo].iloc[0]
        ax  = axes[i]
        try:
            audio, sr = librosa.load(row["file"], sr=16000, mono=True, duration=3.0)
            mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40)
            img = librosa.display.specshow(mfcc, ax=ax, x_axis="time", cmap="magma")
            ax.set_title(f"{emo.capitalize()}", fontsize=11)
            ax.set_xlabel("")
            ax.set_ylabel("MFCC Coeff." if i % nc == 0 else "")
            fig.colorbar(img, ax=ax, format="%+2.0f")
        except Exception:
            ax.set_title(f"{emo.capitalize()} (error)", fontsize=10)

    for j in range(i + 1, len(axes)):
        axes[j].set_visible(False)

    fig.suptitle("MFCC Comparison per Emotion", fontsize=14, y=1.02)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"MFCC comparison saved → {output_path}")


def plot_feature_correlation(df: pd.DataFrame, output_path: str, max_files: int = 200):
    """Feature correlation heatmap (subsample for speed)."""
    sub = df.sample(min(max_files, len(df)), random_state=42)
    X, labels = [], []
    for _, row in sub.iterrows():
        try:
            audio, sr = preprocess_audio(row["file"])
            feat = extract_features(audio, sr)
            X.append(feat)
            labels.append(row["emotion"])
        except Exception:
            pass

    if len(X) < 5:
        logger.warning("Not enough samples for correlation plot.")
        return

    X_arr  = np.array(X)
    names  = feature_names()
    # Show only first 50 features to keep plot legible
    X_sub  = X_arr[:, :50]
    names_sub = names[:50]

    corr = np.corrcoef(X_sub.T)
    fig, ax = plt.subplots(figsize=(14, 12))
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(
        corr, ax=ax, mask=mask, cmap="coolwarm", center=0,
        xticklabels=names_sub, yticklabels=names_sub,
        annot=False, linewidths=0, vmin=-1, vmax=1
    )
    ax.set_title("Feature Correlation Matrix (first 50 features)", fontsize=13, pad=12)
    plt.xticks(rotation=90, fontsize=6)
    plt.yticks(fontsize=6)
    plt.tight_layout()
    fig.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Feature correlation matrix saved → {output_path}")


def main():
    p = argparse.ArgumentParser(description="EDA for emotion speech dataset.")
    p.add_argument("--data_dir",  default="data/raw_audio")
    p.add_argument("--output",    default="reports/eda")
    args = p.parse_args()

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    logger.info(f"Scanning {args.data_dir} …")
    df = scan_dataset(args.data_dir)

    if df.empty:
        logger.error(
            "No audio files found. Download RAVDESS/TESS/SAVEE or run:\n"
            "  python -m src.dataset_download --demo"
        )
        return

    logger.info(f"Found {len(df)} samples across {df['emotion'].nunique()} emotions.")
    logger.info(f"\nClass counts:\n{df['emotion'].value_counts().to_string()}\n")

    plot_class_distribution(df, str(output / "class_distribution.png"))
    plot_duration_distribution(df, str(output / "duration_distribution.png"))
    plot_sample_waveforms(df, str(output / "sample_waveforms.png"))
    plot_mfcc_comparison(df, str(output / "mfcc_comparison.png"))
    plot_feature_correlation(df, str(output / "feature_correlation.png"))

    # Save summary CSV
    summary = df.groupby("emotion")["duration"].agg(["count", "mean", "min", "max"])
    summary.columns = ["count", "avg_dur_sec", "min_dur_sec", "max_dur_sec"]
    summary.to_csv(output / "dataset_summary.csv")

    logger.info(f"\n✅ EDA complete! All charts saved to: {output.resolve()}")


if __name__ == "__main__":
    main()
