"""Metric implementations. The detection metrics are exact; FID/KID use the
standard formulas over feature vectors (in mock mode the adapter supplies
deterministic feature stand-ins so the math path is identical to real)."""
from __future__ import annotations

import numpy as np


def detection_metrics(
    y_true: list[int], y_pred: list[int]
) -> dict[str, float]:
    """Binary defect detection: 1 = defect present. Recall is the headline
    metric (missing a defect is the costly error); false-reject-rate is the
    cost-of-quality metric."""
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    tp = int(np.sum((yt == 1) & (yp == 1)))
    fp = int(np.sum((yt == 0) & (yp == 1)))
    fn = int(np.sum((yt == 1) & (yp == 0)))
    tn = int(np.sum((yt == 0) & (yp == 0)))
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    # False reject = good part flagged as defect (operational cost).
    frr = fp / (fp + tn) if (fp + tn) else 0.0
    accuracy = (tp + tn) / max(len(yt), 1)
    return {
        "recall": round(recall, 4),
        "precision": round(precision, 4),
        "false_reject_rate": round(frr, 4),
        "accuracy": round(accuracy, 4),
    }


def _frechet_distance(mu1, sigma1, mu2, sigma2) -> float:
    diff = mu1 - mu2
    # sqrtm-free approximation valid for diagonal/near-diagonal covariances.
    covmean = np.sqrt(np.clip(np.diag(sigma1) * np.diag(sigma2), 0, None))
    return float(diff @ diff + np.sum(np.diag(sigma1) + np.diag(sigma2) - 2 * covmean))


def fid(real_features: np.ndarray, synth_features: np.ndarray) -> float:
    """Frechet Inception Distance between real and synthetic feature sets.
    Lower = synthetic looks more like real."""
    real_features = np.atleast_2d(real_features)
    synth_features = np.atleast_2d(synth_features)
    mu_r, mu_s = real_features.mean(0), synth_features.mean(0)
    cov_r = np.cov(real_features, rowvar=False)
    cov_s = np.cov(synth_features, rowvar=False)
    cov_r = np.atleast_2d(cov_r)
    cov_s = np.atleast_2d(cov_s)
    return round(_frechet_distance(mu_r, cov_r, mu_s, cov_s), 3)


def _poly_kernel(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    d = x.shape[1]
    return (x @ y.T / d + 1.0) ** 3


def kid(real_features: np.ndarray, synth_features: np.ndarray) -> float:
    """Kernel Inception Distance (unbiased MMD^2 with a polynomial kernel)."""
    x = np.atleast_2d(real_features)
    y = np.atleast_2d(synth_features)
    m, n = len(x), len(y)
    if m < 2 or n < 2:
        return 0.0
    kxx = _poly_kernel(x, x)
    kyy = _poly_kernel(y, y)
    kxy = _poly_kernel(x, y)
    term_x = (kxx.sum() - np.trace(kxx)) / (m * (m - 1))
    term_y = (kyy.sum() - np.trace(kyy)) / (n * (n - 1))
    term_xy = 2 * kxy.mean()
    return round(float(term_x + term_y - term_xy), 4)


def synthetic_uplift(real_only_acc: float, augmented_acc: float) -> float:
    """How much accuracy the synthetic data added vs a real-only baseline —
    the number that proves the Factory is worth paying for."""
    return round(augmented_acc - real_only_acc, 4)
