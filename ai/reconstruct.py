"""Reconstruct an ROI-aligned partial scan into schema 1.0.0 JSON and OBJ."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import numpy as np

from ai.geometry import points_to_grid, grid_to_mesh, mesh_volume_ml, write_obj
from ai.infer import RadialMLP, DEFAULT_MODEL
from shared.validation import IDENTIFIER


def load_scan(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("format") != "limbvolume-points-v1":
        raise ValueError("scan format must be limbvolume-points-v1")
    for key in ("object_id", "roi_id", "body_site", "side", "data_kind", "length_mm", "points_mm"):
        if key not in raw:
            raise ValueError(f"missing scan field: {key}")
    if not isinstance(raw["object_id"], str) or not IDENTIFIER.fullmatch(raw["object_id"]):
        raise ValueError("object_id must be 1..100 characters using ASCII letters, numbers, '_' or '-'")
    if not isinstance(raw["roi_id"], str) or not raw["roi_id"].strip():
        raise ValueError("roi_id must be a nonempty string")
    if raw["body_site"] not in ("arm", "leg", "test_object"):
        raise ValueError("invalid body_site")
    if raw["side"] not in ("left", "right", "not_applicable"):
        raise ValueError("invalid side")
    if raw["data_kind"] not in ("synthetic", "measured"):
        raise ValueError("invalid data_kind")
    observed, mask = points_to_grid(raw["points_mm"], raw["length_mm"])
    return raw, observed, mask


def reconstruct(input_path, output_dir, model_path=DEFAULT_MODEL, measurement_id=None):
    raw, observed, mask = load_scan(input_path)
    if measurement_id is None:
        measurement_id = Path(input_path).stem + "-ai"
    if not isinstance(measurement_id, str) or not IDENTIFIER.fullmatch(measurement_id):
        raise ValueError("measurement_id must be 1..100 characters using ASCII letters, numbers, '_' or '-'")
    model = RadialMLP(model_path)
    start = time.perf_counter()
    radii = model.predict(observed, mask, raw["length_mm"])
    vertices, faces = grid_to_mesh(radii, raw["length_mm"])
    volume = mesh_volume_ml(vertices, faces)
    elapsed_ms = (time.perf_counter() - start) * 1000
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    obj_name = measurement_id + ".obj"
    metadata = {"schema_version": "1.0.0", "measurement_id": measurement_id,
                "object_id": raw["object_id"],
                "recorded_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "body_site": raw["body_site"], "side": raw["side"],
                "roi": {"id": raw["roi_id"], "axis": "+Y", "lower_mm": 0,
                        "upper_mm": raw["length_mm"]},
                "coordinate_system": {"name": "roi-local", "handedness": "right", "up_axis": "+Y"},
                "mesh": {"file": obj_name, "unit": "mm", "closed_surface": True},
                "volume": {"value": volume, "unit": "mL", "source": "mesh"},
                "reconstruction": {"method": "ai", "model": {"name": "radial-mlp",
                                             "version": model.model["model_version"]}},
                "provenance": {"data_kind": raw["data_kind"], "generator": "LimbVolume radial-mlp demo",
                               "description": "ROI-aligned partial points reconstructed with a synthetic-trained demonstration model."}}
    # Diagnostics are separate because measurement schema 1.0.0 has no QC field.
    warnings = []
    if mask.mean() < 0.5:
        warnings.append("Less than half the radial grid is directly observed.")
    if not mask[0].any() or not mask[-1].any():
        warnings.append("One or both ROI boundary rings have no observations.")
    qc = {"measurement_id": measurement_id, "observed_bins": int(mask.sum()), "total_bins": int(mask.size),
          "observed_fraction": float(mask.mean()), "inference_and_mesh_ms": elapsed_ms,
          "observations_preserved": bool(np.array_equal(radii[mask], observed[mask])),
          "warnings": warnings, "clinical_quality_gate": "not_established_for_this_demo"}
    for file in (output / obj_name, output / (measurement_id + ".json"), output / (measurement_id + ".qc.json")):
        if file.exists():
            raise FileExistsError(f"output already exists: {file}; choose a new folder or measurement id")
    write_obj(output / obj_name, vertices, faces)
    (output / (measurement_id + ".json")).write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    (output / (measurement_id + ".qc.json")).write_text(json.dumps(qc, indent=2) + "\n", encoding="utf-8")
    return metadata, qc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True, help="output directory (new filenames required)")
    parser.add_argument("--model", default=str(DEFAULT_MODEL))
    parser.add_argument("--measurement-id")
    args = parser.parse_args()
    metadata, qc = reconstruct(args.input, args.output, args.model, args.measurement_id)
    print(json.dumps({"measurement_id": metadata["measurement_id"], "volume_ml": metadata["volume"]["value"],
                      **qc}, indent=2))


if __name__ == "__main__":
    main()
