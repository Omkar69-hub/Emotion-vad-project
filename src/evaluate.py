"""
evaluate.py
===========
Standalone model evaluation and visualisation script.

Generates:
  • Classification report (console + CSV)
  • Confusion matrix heatmap (PNG)
  • Per-class accuracy bar chart (PNG)
  • ROC curves (one-vs-rest) (PNG)
  • Feature importance plot for Random Forest (PNG)

Run
---
    python -m src.evaluate --data_dir data/raw_audio
    python -m src.evaluate --data_dir data/raw_audio --output_dir reports
"""

import sys
import os
import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
import joblib

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_curve,
    auc,
)
from sklearn.preprocessing import label_binarize

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.train import build_dataset, CANONICAL_EMOTIONS
from src.features import feature_names

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ── Plot styling ──────────────────────────────────────────────
PALETTE = {
    "angry":     "#FF4B4B",
    "happy":     "#FFD700",
    "sad":       "#4B91FF",
    "fearful":   "#A855F7",
    "disgust":   "#22C55E",
    "neutral":   "#94A3B8",
    "surprised": "#FB923C",
}
sns.set_theme(style="darkgrid")
plt.rcParams.update({
    "figure.facecolor": "#0f0c29",
    "axes.facecolor":   "#1e1b4b",
    "text.color":       "#e2e8f0",
    "axes.labelcolor":  "#e2e8f0",
    "xtick.color":      "#94A3B8",
    "ytick.color":      "#94A3B8",
    "grid.color":       "#2d2a5e",
    "axes.titlecolor":  "#e2e8f0",
})


# ── Confusion matrix ──────────────────────────────────────────

def plot_confusion_matrix(cm: np.ndarray, classes: list[str], output_path: str):
    """Save a styled confusion matrix heatmap."""
    fig, ax = plt.subplots(figsize=(9, 7))

    # Normalize by row (recall)
    cm_norm = cm.astype(float) / (cm.sum(axis=1, keepdims=True) + 1e-8)

    sns.heatmap(
        cm_norm,
        annot=cm,          # show raw counts
        fmt="d",
        cmap="Blues",
        xticklabels=[c.capitalize() for c in classes],
        yticklabels=[c.capitalize() for c in classes],
        ax=ax,
        linewidths=0.5,
        linecolor="#2d2a5e",
        cbar_kws={"label": "Normalized Recall"},
    )

    ax.set_xlabel("Predicted Label", fontsize=12, labelpad=12)
    ax.set_ylabel("True Label",      fontsize=12, labelpad=12)
    ax.set_title("Confusion Matrix — Speech Emotion Recognition", fontsize=14, pad=16)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Confusion matrix saved → {output_path}")


# ── Per-class bar chart ───────────────────────────────────────

def plot_class_metrics(report: dict, classes: list[str], output_path: str):
    """Bar chart comparing precision, recall, F1 per class."""
    metrics = ["precision", "recall", "f1-score"]
    data = {m: [report.get(c, {}).get(m, 0) for c in classes] for m in metrics}

    x = np.arange(len(classes))
    width = 0.25
    fig, ax = plt.subplots(figsize=(11, 5))

    colors = ["#667eea", "#f093fb", "#4ade80"]
    for i, (metric, vals) in enumerate(data.items()):
        bars = ax.bar(x + i * width, vals, width, label=metric.capitalize(), color=colors[i], alpha=0.88)
        # Value labels
        for bar, v in zip(bars, vals):
            if v > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                        f"{v:.2f}", ha="center", va="bottom", fontsize=8, color="#e2e8f0")

    ax.set_xlabel("Emotion Class", fontsize=12)
    ax.set_ylabel("Score", fontsize=12)
    ax.set_title("Per-Class Precision / Recall / F1-Score", fontsize=14, pad=12)
    ax.set_xticks(x + width)
    ax.set_xticklabels([c.capitalize() for c in classes], rotation=35, ha="right")
    ax.set_ylim(0, 1.12)
    ax.legend(frameon=False, fontsize=10)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Class metrics chart saved → {output_path}")


# ── ROC curves ───────────────────────────────────────────────

def plot_roc_curves(
    y_true_enc: np.ndarray,
    y_prob: np.ndarray,
    classes: list[str],
    output_path: str,
):
    """One-vs-rest ROC curves for all emotion classes."""
    y_bin = label_binarize(y_true_enc, classes=list(range(len(classes))))
    fig, ax = plt.subplots(figsize=(9, 7))

    for i, cls in enumerate(classes):
        fpr, tpr, _ = roc_curve(y_bin[:, i], y_prob[:, i])
        roc_auc = auc(fpr, tpr)
        color = PALETTE.get(cls, "#667eea")
        ax.plot(fpr, tpr, lw=2, color=color, label=f"{cls.capitalize()} (AUC={roc_auc:.2f})")

    ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.4)
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("False Positive Rate", fontsize=12)
    ax.set_ylabel("True Positive Rate", fontsize=12)
    ax.set_title("ROC Curves — One-vs-Rest (per Emotion)", fontsize=14, pad=12)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"ROC curves saved → {output_path}")


# ── Feature importance ────────────────────────────────────────

def plot_feature_importance(pipeline, feat_names: list[str], output_path: str, top_n: int = 30):
    """Horizontal bar chart of top-N most important features (RF only)."""
    try:
        clf = pipeline.named_steps.get("clf")
        if not hasattr(clf, "feature_importances_"):
            logger.info("Classifier has no feature_importances_ — skipping plot.")
            return

        importances = clf.feature_importances_
        indices = np.argsort(importances)[::-1][:top_n]
        top_names  = [feat_names[i] if i < len(feat_names) else f"feat_{i}" for i in indices]
        top_values = importances[indices]

        fig, ax = plt.subplots(figsize=(9, 8))
        colors = plt.cm.viridis(np.linspace(0.3, 0.9, top_n))
        bars = ax.barh(range(top_n), top_values[::-1], color=colors[::-1], alpha=0.9)
        ax.set_yticks(range(top_n))
        ax.set_yticklabels([n for n in reversed(top_names)], fontsize=8)
        ax.set_xlabel("Importance Score", fontsize=11)
        ax.set_title(f"Top {top_n} Most Important Features (Random Forest)", fontsize=13, pad=12)
        plt.tight_layout()
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        logger.info(f"Feature importance plot saved → {output_path}")
    except Exception as exc:
        logger.warning(f"Feature importance plot failed: {exc}")


# ── Main evaluation logic ────────────────────────────────────

def evaluate(
    data_dir: str,
    model_path: str,
    encoder_path: str,
    output_dir: str,
    vad_method: str = "auto",
):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # ── Load artefacts ──
    logger.info("Loading model and encoder…")
    pipeline = joblib.load(model_path)
    le       = joblib.load(encoder_path)
    classes  = list(le.classes_)

    # ── Build dataset ──
    logger.info("Building dataset for evaluation…")
    X, y = build_dataset(data_dir, apply_augmentation=False, vad_method=vad_method)
    y_enc = le.transform(y)

    # ── Predictions ──
    logger.info("Running predictions…")
    y_pred = pipeline.predict(X)
    y_prob = pipeline.predict_proba(X)

    # ── Metrics ──
    acc = (y_pred == y_enc).mean()
    report_dict = classification_report(y_enc, y_pred, target_names=classes, output_dict=True)
    report_str  = classification_report(y_enc, y_pred, target_names=classes)
    cm          = confusion_matrix(y_enc, y_pred)

    logger.info(f"\nOverall Accuracy: {acc:.4f}")
    logger.info("\n" + report_str)

    # ── Save report CSV ──
    df_report = pd.DataFrame(report_dict).transpose()
    csv_path  = output_dir / "classification_report.csv"
    df_report.to_csv(csv_path)
    logger.info(f"Classification report CSV → {csv_path}")

    # ── Plots ──
    plot_confusion_matrix(cm, classes, str(output_dir / "confusion_matrix.png"))
    plot_class_metrics(report_dict, classes, str(output_dir / "class_metrics.png"))
    plot_roc_curves(y_enc, y_prob, classes, str(output_dir / "roc_curves.png"))

    feat_names_list = feature_names()
    plot_feature_importance(pipeline, feat_names_list, str(output_dir / "feature_importance.png"))

    logger.info(f"\n✅ Evaluation complete! Reports saved to: {output_dir.resolve()}")
    return {"accuracy": acc, "report": report_dict, "confusion_matrix": cm}


# ── CLI ──────────────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="Evaluate the trained SER model.")
    p.add_argument("--data_dir",    default="data/raw_audio")
    p.add_argument("--model_path",  default="models/emotion_model.pkl")
    p.add_argument("--encoder_path",default="models/label_encoder.pkl")
    p.add_argument("--output_dir",  default="reports")
    p.add_argument("--vad",         default="auto", choices=["auto","energy","webrtc"])
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    evaluate(
        data_dir=args.data_dir,
        model_path=args.model_path,
        encoder_path=args.encoder_path,
        output_dir=args.output_dir,
        vad_method=args.vad,
    )
