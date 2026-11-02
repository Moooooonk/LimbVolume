"""NumPy-only JSON model inference; no PyTorch dependency during reconstruction."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from ai import MODEL_FORMAT, ANGLES, PROFILES
from ai.geometry import features_from_grid

DEFAULT_MODEL = Path(__file__).parent / "artifacts" / "demo-model.json"


class RadialMLP:
    def __init__(self, path=DEFAULT_MODEL):
        self.path = Path(path)
        self.model = json.loads(self.path.read_text(encoding="utf-8"))
        contract = {"format": MODEL_FORMAT, "profiles": PROFILES, "angles": ANGLES,
                    "radius_scale_mm": 100, "length_scale_mm": 500,
                    "min_radius_mm": 5, "max_radius_mm": 150}
        for key, expected in contract.items():
            if self.model.get(key) != expected:
                raise ValueError(f"invalid model contract: {key}")
        if not self.model.get("model_version"):
            raise ValueError("model_version is required")
        self.layers = []
        width = 513
        for layer in self.model.get("layers", []):
            weights = np.asarray(layer["weights"], dtype=np.float64)
            bias = np.asarray(layer["bias"], dtype=np.float64)
            if weights.ndim != 2 or weights.shape[1] != width or bias.shape != (weights.shape[0],):
                raise ValueError("dense layer dimensions do not match")
            if not np.all(np.isfinite(weights)) or not np.all(np.isfinite(bias)):
                raise ValueError("model contains non-finite parameters")
            activation = layer["activation"]
            if activation not in ("relu", "linear"):
                raise ValueError("unsupported activation")
            self.layers.append((weights, bias, activation))
            width = weights.shape[0]
        if width != 256 or not self.layers or self.layers[-1][2] != "linear":
            raise ValueError("model must end with 256 linear outputs")

    def predict_features(self, features):
        values = np.asarray(features, dtype=np.float64)
        if values.shape != (513,) or not np.all(np.isfinite(values)):
            raise ValueError("features must be a finite vector of length 513")
        for weights, bias, activation in self.layers:
            values = weights @ values + bias
            if activation == "relu":
                values = np.maximum(values, 0)
        return np.clip(values * 100, 5, 150).reshape(PROFILES, ANGLES)

    def predict(self, observed_radii_mm, mask, length_mm):
        observed = np.asarray(observed_radii_mm, dtype=np.float64).reshape(PROFILES, ANGLES)
        valid = np.asarray(mask, dtype=bool).reshape(PROFILES, ANGLES)
        result = self.predict_features(features_from_grid(observed, valid, length_mm))
        result[valid] = observed[valid]
        return result
