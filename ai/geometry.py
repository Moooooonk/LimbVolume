"""ROI-local radial grids, a transparent interpolation baseline, and closed meshes."""

from __future__ import annotations

from numbers import Real
from pathlib import Path
import numpy as np

from ai import ANGLES, PROFILES, RADIUS_SCALE_MM, LENGTH_SCALE_MM


def validate_length(length_mm: float) -> float:
    if isinstance(length_mm, bool) or not isinstance(length_mm, Real):
        raise ValueError("length_mm must be a number")
    length = float(length_mm)
    if not np.isfinite(length) or not 1.0 <= length <= 2000.0:
        raise ValueError("length_mm must be finite and between 1 and 2000 mm")
    return length


def points_to_grid(points_mm, length_mm: float):
    """Median radial distance in nearest-ring/nearest-angle bins.

    The input must already be aligned to the ROI axis, with its center at x=z=0.
    This function does not estimate the axis or silently reject out-of-ROI points.
    """
    length = validate_length(length_mm)
    points = np.asarray(points_mm, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
        raise ValueError("points_mm must be a nonempty N x 3 array")
    if not np.all(np.isfinite(points)):
        raise ValueError("point coordinates must be finite")
    if np.any(points[:, 1] < -0.001) or np.any(points[:, 1] > length + 0.001):
        raise ValueError("point y coordinates lie outside the declared ROI")
    radii = np.hypot(points[:, 0], points[:, 2])
    if np.any(radii < 5.0) or np.any(radii > 150.0):
        raise ValueError("radial distances must lie in the supported 5..150 mm range")
    rings = np.rint(np.clip(points[:, 1] / length, 0, 1) * (PROFILES - 1)).astype(int)
    theta = np.mod(np.arctan2(points[:, 2], points[:, 0]), 2 * np.pi)
    angles = np.rint(theta * ANGLES / (2 * np.pi)).astype(int) % ANGLES
    grid = np.zeros((PROFILES, ANGLES), dtype=np.float64)
    mask = np.zeros_like(grid, dtype=bool)
    for ring, angle in set(zip(rings.tolist(), angles.tolist())):
        values = radii[(rings == ring) & (angles == angle)]
        grid[ring, angle] = float(np.median(values))
        mask[ring, angle] = True
    return grid, mask


def features_from_grid(observed_radii_mm, mask, length_mm: float):
    length = validate_length(length_mm)
    observed = np.asarray(observed_radii_mm, dtype=np.float64).reshape(PROFILES, ANGLES)
    valid = np.asarray(mask, dtype=bool).reshape(PROFILES, ANGLES)
    if not np.all(np.isfinite(observed)):
        raise ValueError("observed radii must be finite")
    if np.any(observed[valid] < 5) or np.any(observed[valid] > 150):
        raise ValueError("valid observed radii must be in 5..150 mm")
    if not np.any(valid):
        raise ValueError("at least one observed bin is required")
    clean = np.where(valid, observed, 0.0)
    return np.concatenate((clean.ravel() / RADIUS_SCALE_MM,
                           valid.astype(np.float64).ravel(),
                           [length / LENGTH_SCALE_MM]))


def interpolate_grid(observed_radii_mm, mask):
    """Periodic linear interpolation in angle, then linear interpolation along Y.

    A row with a single observed angle is filled with that radius. Empty rows are
    interpolated from the nearest available rows. Existing observations stay fixed.
    """
    observed = np.asarray(observed_radii_mm, dtype=np.float64).reshape(PROFILES, ANGLES)
    valid = np.asarray(mask, dtype=bool).reshape(PROFILES, ANGLES)
    if not np.any(valid) or not np.all(np.isfinite(observed[valid])):
        raise ValueError("finite observed radii are required")
    result = np.zeros_like(observed)
    available = []
    for i in range(PROFILES):
        indices = np.flatnonzero(valid[i])
        if len(indices):
            available.append(i)
            result[i] = np.interp(np.arange(ANGLES), indices, observed[i, indices], period=ANGLES)
    for j in range(ANGLES):
        result[:, j] = np.interp(np.arange(PROFILES), available, result[available, j])
    result[valid] = observed[valid]
    return result


def grid_to_mesh(radii_mm, length_mm: float):
    """Build outward-facing triangular sides and flat lower/upper ROI caps."""
    length = validate_length(length_mm)
    radii = np.asarray(radii_mm, dtype=np.float64).reshape(PROFILES, ANGLES)
    if not np.all(np.isfinite(radii)) or np.any(radii <= 0):
        raise ValueError("mesh radii must be finite and positive")
    theta = np.arange(ANGLES) * 2 * np.pi / ANGLES
    yy = np.linspace(0, length, PROFILES)
    vertices = np.column_stack(((radii * np.cos(theta)).ravel(),
                                np.repeat(yy, ANGLES),
                                (radii * np.sin(theta)).ravel()))
    vertices = np.vstack((vertices, [0, 0, 0], [0, length, 0]))
    faces = []
    for i in range(PROFILES - 1):
        for j in range(ANGLES):
            k = (j + 1) % ANGLES
            a, b, c, d = i * ANGLES + j, (i + 1) * ANGLES + j, (i + 1) * ANGLES + k, i * ANGLES + k
            faces.extend(((a, b, c), (a, c, d)))
    lower, upper = PROFILES * ANGLES, PROFILES * ANGLES + 1
    for j in range(ANGLES):
        k = (j + 1) % ANGLES
        faces.extend(((lower, j, k), (upper, (PROFILES - 1) * ANGLES + k,
                                     (PROFILES - 1) * ANGLES + j)))
    return vertices, np.asarray(faces, dtype=np.int64)


def mesh_volume_ml(vertices, faces):
    vertices = np.asarray(vertices, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    shifted = vertices - vertices.mean(axis=0)
    tri = shifted[faces]
    signed_mm3 = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0
    if signed_mm3 <= 0 or not np.isfinite(signed_mm3):
        raise ValueError("mesh must have outward-facing triangles and positive volume")
    return float(signed_mm3 / 1000.0)


def grid_volume_ml(radii_mm, length_mm):
    return mesh_volume_ml(*grid_to_mesh(radii_mm, length_mm))


def write_obj(path, vertices, faces):
    """Export mm coordinates. OBJ faces use one-based indices."""
    lines = ["# LimbVolume synthetic/demo mesh; ROI-local millimeters"]
    lines += ["v " + " ".join(f"{value:.9f}" for value in vertex) for vertex in vertices]
    lines += ["f " + " ".join(str(int(index) + 1) for index in face) for face in faces]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
