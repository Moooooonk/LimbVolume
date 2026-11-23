import json
from pathlib import Path

import numpy as np
import pytest

from ai.evaluate import evaluate
from ai.infer import DEFAULT_MODEL, RadialMLP
from ai.reconstruct import load_scan, reconstruct

ARTIFACTS = DEFAULT_MODEL.parent


def test_exported_weights_match_independent_pytorch_forward():
    torch = pytest.importorskip("torch", exc_type=ImportError)
    golden = json.loads((ARTIFACTS / "golden.json").read_text(encoding="utf-8"))
    model = RadialMLP()
    values = torch.tensor(golden["features"], dtype=torch.float32)
    with torch.no_grad():
        for weights, bias, activation in model.layers:
            values = torch.nn.functional.linear(values, torch.tensor(weights, dtype=torch.float32),
                                                torch.tensor(bias, dtype=torch.float32))
            if activation == "relu":
                values = torch.relu(values)
    predicted = np.clip(values.numpy().astype(np.float64) * 100, 5, 150)
    valid = np.array(golden["mask"], dtype=bool)
    predicted[valid] = np.array(golden["observed_radii_mm"])[valid]
    np.testing.assert_allclose(
        predicted, golden["expected_radii_mm"], rtol=0, atol=golden["tolerance_mm"]
    )


def test_model_rejects_wrong_contract_and_nonfinite_weights(tmp_path):
    raw = json.loads(DEFAULT_MODEL.read_text(encoding="utf-8"))
    raw["profiles"] = 23
    path = tmp_path / "wrong.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="profiles"):
        RadialMLP(path)
    raw["profiles"] = 16
    raw["layers"][0]["weights"][0][0] = float("nan")
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="non-finite"):
        RadialMLP(path)


def test_reconstruct_metadata_mesh_qc_and_overwrite_protection(tmp_path):
    from tools.check_examples import SCHEMA, check_structure, read_obj, signed_volume_mm3
    repo = Path(__file__).resolve().parents[2]
    source = repo / "examples" / "synthetic-limb" / "partial-a.json"
    metadata, qc = reconstruct(source, tmp_path)
    check_structure(metadata, SCHEMA)
    assert metadata["provenance"]["data_kind"] == "synthetic"
    assert metadata["body_site"] == "leg"
    assert qc["observations_preserved"]
    vertices, faces = read_obj(tmp_path / metadata["mesh"]["file"])
    assert signed_volume_mm3(vertices, faces) / 1000 == pytest.approx(metadata["volume"]["value"], rel=1e-10)
    with pytest.raises(FileExistsError):
        reconstruct(source, tmp_path)


def test_scan_rejects_unknown_data_kind_and_bad_object_id(tmp_path):
    repo = Path(__file__).resolve().parents[2]
    raw = json.loads((repo / "examples" / "synthetic-limb" / "partial-a.json").read_text(encoding="utf-8"))
    path = tmp_path / "scan.json"
    raw["data_kind"] = "clinical-looking-demo"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="data_kind"):
        load_scan(path)
    raw["data_kind"] = "synthetic"
    raw["object_id"] = "../outside"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="object_id"):
        load_scan(path)


def test_evaluation_rejects_shape_leakage(tmp_path):
    training = {"split_shape_ids": {"train": [1, 2], "validation": [3], "test": [2]}}
    path = tmp_path / "leaking-training.json"
    path.write_text(json.dumps(training), encoding="utf-8")
    result = tmp_path / "result"
    with pytest.raises(ValueError, match="overlap"):
        evaluate(DEFAULT_MODEL, path, result)
    assert not result.exists()


@pytest.mark.parametrize("change", ["seed", "exchange_train_and_test"])
def test_evaluation_rejects_mismatched_training_record(tmp_path, change):
    training = json.loads((ARTIFACTS / "training.json").read_text(encoding="utf-8"))
    if change == "seed":
        training["seed"] += 1
        expected_error = "does not match"
    else:
        train = training["split_shape_ids"]["train"]
        test = training["split_shape_ids"]["test"]
        train[0], test[0] = test[0], train[0]
        expected_error = "split IDs do not match"
    path = tmp_path / "training.json"
    path.write_text(json.dumps(training), encoding="utf-8")
    result = tmp_path / "result"
    with pytest.raises(ValueError, match=expected_error):
        evaluate(DEFAULT_MODEL, path, result)
    assert not result.exists()
