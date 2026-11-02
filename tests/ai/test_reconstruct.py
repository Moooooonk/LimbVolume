"""Keep reconstruction identifiers compatible with the upload API."""

import json

import pytest
from fastapi.testclient import TestClient

from ai import MODEL_FORMAT
from ai.reconstruct import reconstruct
from api.app import create_app


@pytest.fixture
def model_path(tmp_path):
    # A constant-radius fixture exercises JSON inference without model training.
    model = {
        "format": MODEL_FORMAT, "profiles": 16, "angles": 16,
        "radius_scale_mm": 100, "length_scale_mm": 500,
        "min_radius_mm": 5, "max_radius_mm": 150,
        "model_version": "identifier-test",
        "layers": [{"weights": [[0.0] * 513] * 256,
                    "bias": [0.3] * 256, "activation": "linear"}],
    }
    path = tmp_path / "model.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    return path


def write_scan(tmp_path, object_id="object-1", stem="scan"):
    scan = {
        "format": "limbvolume-points-v1", "object_id": object_id,
        "roi_id": "leg-roi", "body_site": "leg", "side": "left",
        "data_kind": "synthetic", "length_mm": 300,
        "points_mm": [[30, 0, 0], [30, 300, 0]],
    }
    path = tmp_path / (stem + ".json")
    path.write_text(json.dumps(scan), encoding="utf-8")
    return path


def assert_upload_succeeds(tmp_path, output, metadata):
    identifier = metadata["measurement_id"]
    json_path = output / (identifier + ".json")
    obj_path = output / metadata["mesh"]["file"]
    with TestClient(create_app(tmp_path / "store")) as client:
        response = client.post("/api/records", files={
            "metadata": (json_path.name, json_path.read_bytes(), "application/json"),
            "mesh": (obj_path.name, obj_path.read_bytes(), "text/plain"),
        })
        assert response.status_code == 201, response.text
        assert response.json()["measurement_id"] == identifier
        assert response.json()["object_id"] == metadata["object_id"]
        assert client.get(f"/api/records/{identifier}").status_code == 200


@pytest.mark.parametrize("field", ["measurement_id", "object_id"])
@pytest.mark.parametrize("length", [1, 100])
def test_identifier_boundaries_upload_successfully(tmp_path, model_path, field, length):
    identifiers = {"measurement_id": "measurement-1", "object_id": "object-1"}
    identifiers[field] = "x" * length
    scan = write_scan(tmp_path, identifiers["object_id"])
    output = tmp_path / "result"
    metadata, _ = reconstruct(scan, output, model_path, identifiers["measurement_id"])

    assert metadata[field] == identifiers[field]
    assert_upload_succeeds(tmp_path, output, metadata)


@pytest.mark.parametrize("field", ["measurement_id", "object_id"])
@pytest.mark.parametrize("length", [0, 101])
def test_invalid_identifier_length_creates_no_output(tmp_path, model_path, field, length):
    identifiers = {"measurement_id": "measurement-1", "object_id": "object-1"}
    identifiers[field] = "x" * length
    scan = write_scan(tmp_path, identifiers["object_id"])
    output = tmp_path / "result"

    with pytest.raises(ValueError, match=field):
        reconstruct(scan, output, model_path, identifiers["measurement_id"])
    assert not output.exists()


def test_default_identifier_includes_suffix_in_100_character_limit(tmp_path, model_path):
    scan = write_scan(tmp_path, stem="x" * 97)
    output = tmp_path / "result"
    metadata, _ = reconstruct(scan, output, model_path)

    assert metadata["measurement_id"] == "x" * 97 + "-ai"
    assert_upload_succeeds(tmp_path, output, metadata)


def test_default_identifier_over_100_characters_creates_no_output(tmp_path, model_path):
    scan = write_scan(tmp_path, stem="x" * 98)
    output = tmp_path / "result"

    with pytest.raises(ValueError, match="measurement_id"):
        reconstruct(scan, output, model_path)
    assert not output.exists()
