"""Deterministic smooth tapered elliptical synthetic shapes, not patient data."""

from __future__ import annotations

import numpy as np
from ai import PROFILES, ANGLES


def complete_shape(shape_id: int, seed: int = 20261012):
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(shape_id)]))
    t = np.linspace(0, 1, PROFILES)
    theta = np.arange(ANGLES) * 2 * np.pi / ANGLES
    base = rng.uniform(24, 62)
    taper = rng.uniform(-0.28, 0.28)
    bulge = rng.uniform(-0.08, 0.20)
    profile = base * (1 + taper * (t - 0.5) + bulge * np.sin(np.pi * t) ** 2)
    eccentricity = rng.uniform(0.85, 1.18)
    rx = profile * eccentricity
    rz = profile / eccentricity
    phi = rng.uniform(-np.pi, np.pi)
    angle = theta[None, :] - phi
    elliptical = 1.0 / np.sqrt((np.cos(angle) / rx[:, None]) ** 2 +
                               (np.sin(angle) / rz[:, None]) ** 2)
    amplitude = rng.uniform(0, 0.035)
    phase = rng.uniform(-np.pi, np.pi)
    radii = elliptical * (1 + amplitude * np.cos(3 * theta[None, :] + phase) *
                          np.sin(np.pi * t[:, None]))
    length = float(rng.uniform(220, 450))
    return length, radii


def partial_observation(radii_mm, shape_id: int, view_id: int, coverage_deg=None,
                        seed: int = 20261012, noise_std_mm: float = 0.5):
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(shape_id), int(view_id), 19]))
    coverage = float(coverage_deg if coverage_deg is not None else rng.uniform(90, 290))
    if not 0 < coverage <= 360:
        raise ValueError("coverage must be in (0, 360]")
    center = rng.uniform(-np.pi, np.pi)
    theta = np.arange(ANGLES) * 2 * np.pi / ANGLES
    # Mild variation in scan direction along the ROI imitates a changing camera view.
    drift = rng.uniform(-0.15, 0.15) * np.linspace(-1, 1, PROFILES)
    difference = np.angle(np.exp(1j * (theta[None, :] - center - drift[:, None])))
    mask = np.abs(difference) <= np.deg2rad(coverage) / 2
    mask &= rng.random(mask.shape) > 0.02
    noisy = np.asarray(radii_mm) + rng.normal(0, noise_std_mm, (PROFILES, ANGLES))
    observed = np.where(mask, np.clip(noisy, 5, 150), 0)
    return observed, mask


def grid_points(observed, mask, length_mm):
    theta = np.arange(ANGLES) * 2 * np.pi / ANGLES
    yy = np.linspace(0, length_mm, PROFILES)
    points = np.stack((observed * np.cos(theta),
                       np.broadcast_to(yy[:, None], observed.shape),
                       observed * np.sin(theta)), axis=-1)
    return points[np.asarray(mask, dtype=bool)]


def split_shape_ids(count: int = 1000, seed: int = 20261012):
    """Split original complete shapes first; all partial views follow their parent."""
    if count < 20:
        raise ValueError("at least 20 complete shapes are required")
    shuffled = np.random.default_rng(seed).permutation(count)
    train_stop, val_stop = int(count * 0.75), int(count * 0.90)
    return {"train": shuffled[:train_stop].tolist(),
            "validation": shuffled[train_stop:val_stop].tolist(),
            "test": shuffled[val_stop:].tolist()}


def training_arrays(shape_ids, views=3, seed=20261012):
    from ai.geometry import features_from_grid
    features, targets, masks = [], [], []
    for shape_id in shape_ids:
        length, radii = complete_shape(shape_id, seed)
        for view_id in range(views):
            observed, mask = partial_observation(radii, shape_id, view_id, seed=seed)
            features.append(features_from_grid(observed, mask, length))
            targets.append(radii.ravel() / 100)
            masks.append(mask.ravel())
    return (np.asarray(features, dtype=np.float32), np.asarray(targets, dtype=np.float32),
            np.asarray(masks, dtype=bool))
