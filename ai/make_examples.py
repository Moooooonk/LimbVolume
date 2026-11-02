"""Write two comparable, explicitly synthetic leg-shaped example packages."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from ai.geometry import grid_to_mesh, mesh_volume_ml, write_obj
from ai.reconstruct import reconstruct
from ai.synthetic import complete_shape, partial_observation, grid_points


def make_examples(output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    if any(output.glob("*.json")) or any(output.glob("*.obj")):
        raise FileExistsError("example JSON/OBJ files already exist; use a fresh output directory")
    length, reference = complete_shape(733)
    timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    for index, suffix in enumerate(("a", "b")):
        radii = reference * (1 + 0.05 * index)
        observed, mask = partial_observation(radii, 733, 77, coverage_deg=180, noise_std_mm=0.5)
        scan = {"format": "limbvolume-points-v1", "length_mm": length,
                "points_mm": grid_points(observed, mask, length).tolist(),
                "object_id": "synthetic-limb-pair", "roi_id": "synthetic-leg-roi",
                "body_site": "leg", "side": "left", "data_kind": "synthetic"}
        scan_path = output / f"partial-{suffix}.json"
        scan_path.write_text(json.dumps(scan, indent=2) + "\n", encoding="utf-8")
        vertices, faces = grid_to_mesh(radii, length)
        obj_name = f"complete-{suffix}.obj"
        write_obj(output / obj_name, vertices, faces)
        metadata = {"schema_version": "1.0.0", "measurement_id": f"synthetic-complete-{suffix}",
                    "object_id": scan["object_id"], "recorded_at": timestamp, "body_site": "leg", "side": "left",
                    "roi": {"id": scan["roi_id"], "axis": "+Y", "lower_mm": 0, "upper_mm": length},
                    "coordinate_system": {"name": "roi-local", "handedness": "right", "up_axis": "+Y"},
                    "mesh": {"file": obj_name, "unit": "mm", "closed_surface": True},
                    "volume": {"value": mesh_volume_ml(vertices, faces), "unit": "mL", "source": "mesh"},
                    "reconstruction": {"method": "analytic_reference"},
                    "provenance": {"data_kind": "synthetic", "generator": "ai.synthetic.complete_shape-v1",
                                   "description": "Generated complete radial-grid reference; no human scan or clinical measurement."}}
        (output / f"complete-{suffix}.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        reconstruct(scan_path, output, measurement_id=f"synthetic-reconstructed-{suffix}")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="examples/synthetic-limb")
    args = parser.parse_args()
    print(make_examples(args.output))


if __name__ == "__main__":
    main()
