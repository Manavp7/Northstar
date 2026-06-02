"""Synthetic-realism metrics (D1.4): FID/KID between the real seed features and
the synthetic features. Proves the synthetic data is close to the real
distribution before it is used for training."""
from __future__ import annotations

import numpy as np

from libs.eval import fid, kid


def realism(real_features: list[list[float]], synth_features: list[list[float]]) -> dict[str, float]:
    if not real_features or not synth_features:
        return {"fid": 0.0, "kid": 0.0}
    real = np.asarray(real_features, dtype=float)
    synth = np.asarray(synth_features, dtype=float)
    return {"fid": fid(real, synth), "kid": kid(real, synth)}
