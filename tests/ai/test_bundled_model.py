"""Keep the distributed model, golden input and iOS resource copies consistent."""

import json
from pathlib import Path

import numpy as np
import pytest

from ai.geometry import features_from_grid, grid_volume_ml
from ai.infer import RadialMLP
from ai.synthetic import complete_shape, partial_observation, split_shape_ids


ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "ai" / "artifacts"


def test_golden_input_comes_from_held_out_shape():
    training = json.loads((ARTIFACTS / "training.json").read_text(encoding="utf-8"))
    model = RadialMLP()
    golden = json.loads((ARTIFACTS / "golden.json").read_text(encoding="utf-8"))
    for key, value in model.model["training"].items():
        assert training[key] == value
    splits = split_shape_ids(training["shape_count"], training["seed"])
    assert training["split_shape_ids"] == splits
    assert training["split_counts"] == {name: len(ids) for name, ids in splits.items()}
    assert golden["shape_id"] in splits["test"]
    assert golden["shape_id"] not in splits["train"] + splits["validation"]

    length, full = complete_shape(golden["shape_id"], training["seed"])
    observed, mask = partial_observation(
        full, golden["shape_id"], 0, coverage_deg=180, seed=training["seed"]
    )
    assert golden["length_mm"] == length
    np.testing.assert_allclose(golden["observed_radii_mm"], observed.ravel(), atol=1e-12, rtol=0)
    np.testing.assert_array_equal(golden["mask"], mask.ravel())


def test_bundled_model_matches_golden_radii_and_volume():
    golden = json.loads((ARTIFACTS / "golden.json").read_text(encoding="utf-8"))
    observed = np.asarray(golden["observed_radii_mm"]).reshape(16, 16)
    mask = np.asarray(golden["mask"], dtype=bool).reshape(16, 16)
    length = golden["length_mm"]
    np.testing.assert_allclose(
        features_from_grid(observed, mask, length), golden["features"], atol=1e-12, rtol=0
    )
    predicted = RadialMLP().predict(observed, mask, length)
    np.testing.assert_allclose(predicted.ravel(), golden["expected_radii_mm"], atol=1e-9, rtol=0)
    np.testing.assert_array_equal(predicted[mask], observed[mask])
    assert grid_volume_ml(predicted, length) == pytest.approx(golden["expected_volume_ml"], abs=1e-9)


def test_ios_resources_match_shared_model_and_input():
    app_resources = ROOT / "ios" / "LimbVolumeApp" / "Resources"
    core_fixtures = ROOT / "ios" / "LimbVolumeCore" / "Tests" / "LimbVolumeCoreTests" / "Fixtures"
    for name in ("demo-model.json", "golden.json"):
        shared = (ARTIFACTS / name).read_bytes()
        assert (app_resources / name).read_bytes() == shared
        assert (core_fixtures / name).read_bytes() == shared
    assert (app_resources / "partial-a.json").read_bytes() == (
        ROOT / "examples" / "synthetic-limb" / "partial-a.json"
    ).read_bytes()
