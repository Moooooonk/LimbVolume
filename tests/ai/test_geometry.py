from collections import Counter
import math
import numpy as np
import pytest

from ai.geometry import (features_from_grid, grid_to_mesh, grid_volume_ml,
                         interpolate_grid, mesh_volume_ml, points_to_grid)
from ai.synthetic import complete_shape, grid_points, partial_observation, split_shape_ids


def test_closed_outward_mesh_and_polygon_cylinder_volume():
    vertices, faces = grid_to_mesh(np.full((16, 16), 30.0), 300.0)
    assert vertices.shape == (258, 3)
    assert faces.shape == (512, 3)
    count, direction = Counter(), Counter()
    for face in faces.tolist():
        for a, b in zip(face, face[1:] + face[:1]):
            edge = tuple(sorted((a, b)))
            count[edge] += 1
            direction[edge] += 1 if a < b else -1
    assert set(count.values()) == {2}
    assert set(direction.values()) == {0}
    assert len(vertices) - len(count) + len(faces) == 2
    polygon_area_mm2 = 16 * 30 ** 2 * math.sin(2 * math.pi / 16) / 2
    assert mesh_volume_ml(vertices, faces) == pytest.approx(polygon_area_mm2 * 300 / 1000, rel=1e-12)


def test_volume_is_translation_invariant_and_scales_cubically():
    length, radii = complete_shape(1)
    vertices, faces = grid_to_mesh(radii, length)
    reference = mesh_volume_ml(vertices, faces)
    assert mesh_volume_ml(vertices + np.array([1e6, -3e6, 2e6]), faces) == pytest.approx(reference, rel=1e-10)
    assert mesh_volume_ml(vertices * 2, faces) == pytest.approx(reference * 8, rel=1e-12)
    with pytest.raises(ValueError, match="outward"):
        mesh_volume_ml(vertices, faces[:, ::-1])


def test_nearest_bin_and_median_round_trip():
    length, full = complete_shape(11)
    observed, mask = partial_observation(full, 11, 0, 180, noise_std_mm=0)
    points = grid_points(observed, mask, length)
    got, valid = points_to_grid(points, length)
    assert np.array_equal(valid, mask)
    assert got == pytest.approx(observed, abs=1e-12)
    # Three observations in the first available cell; median, not last observation.
    i, j = np.argwhere(mask)[0]
    theta = j * 2 * np.pi / 16
    rr = observed[i, j]
    more = [[(rr + d) * np.cos(theta), i * length / 15, (rr + d) * np.sin(theta)] for d in (-2, 4)]
    got, _ = points_to_grid(np.vstack([points, more]), length)
    assert got[i, j] == pytest.approx(rr)


@pytest.mark.parametrize("points,length", [([], 300), ([[30, 301, 0]], 300),
                          ([[30, -1, 0]], 300), ([[np.nan, 2, 0]], 300),
                          ([[151, 10, 0]], 300), ([[30, 2, 0]], 0),
                          ([[30, 0, 0]], True), ([[30, 2, 0]], "300")])
def test_invalid_points_are_rejected(points, length):
    with pytest.raises(ValueError):
        points_to_grid(points, length)


def test_features_zero_missing_bins_and_preserve_contract_order():
    grid = np.full((16, 16), 42.0)
    mask = np.zeros((16, 16), dtype=bool)
    mask[2, 3] = True
    values = features_from_grid(grid, mask, 300)
    assert values.shape == (513,)
    assert values[2 * 16 + 3] == 0.42
    assert values[:256].sum() == 0.42
    assert values[256 + 2 * 16 + 3] == 1
    assert values[-1] == 0.6


def test_interpolation_wraps_angle_and_handles_empty_rows():
    grid = np.zeros((16, 16))
    mask = np.zeros_like(grid, dtype=bool)
    grid[0, 1], grid[0, 15] = 10, 30
    grid[15, 1], grid[15, 15] = 20, 40
    mask[[0, 0, 15, 15], [1, 15, 1, 15]] = True
    filled = interpolate_grid(grid, mask)
    assert filled[0, 0] == pytest.approx(20)
    assert filled[15, 0] == pytest.approx(30)
    assert filled[3, 0] == pytest.approx(22)
    assert np.array_equal(filled[mask], grid[mask])


def test_shape_split_is_disjoint_complete_and_reproducible():
    split = split_shape_ids(1000)
    assert [len(split[name]) for name in ("train", "validation", "test")] == [750, 150, 100]
    assert not set(split["train"]) & set(split["validation"])
    assert not set(split["train"]) & set(split["test"])
    assert not set(split["validation"]) & set(split["test"])
    assert set(sum(split.values(), [])) == set(range(1000))
    assert split == split_shape_ids(1000)


def test_generated_shape_and_partial_views_are_reproducible():
    length_a, full_a = complete_shape(29)
    length_b, full_b = complete_shape(29)
    assert length_a == length_b
    assert np.array_equal(full_a, full_b)
    a, ma = partial_observation(full_a, 29, 0, 180)
    b, mb = partial_observation(full_b, 29, 0, 180)
    assert np.array_equal(a, b)
    assert np.array_equal(ma, mb)
    assert grid_volume_ml(full_a, length_a) > 0
