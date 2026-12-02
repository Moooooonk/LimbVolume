"""Check the six public measurement examples and the bundled inference model."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ai.infer import RadialMLP
from ai.reconstruct import load_scan
from shared.validation import validate_pair


REQUIRED_RECORDS = (
    "synthetic-box/box-a.json",
    "synthetic-box/box-b.json",
    "synthetic-limb/complete-a.json",
    "synthetic-limb/complete-b.json",
    "synthetic-limb/synthetic-reconstructed-a.json",
    "synthetic-limb/synthetic-reconstructed-b.json",
)


def main():
    examples = ROOT / "examples"
    records = {examples / name for name in REQUIRED_RECORDS}
    records.update(mesh.with_suffix(".json") for mesh in examples.rglob("*.obj"))
    for record in sorted(records):
        metadata = json.loads(record.read_text(encoding="utf-8"))
        mesh = record.with_suffix(".obj")
        validate_pair(metadata, mesh.read_text(encoding="utf-8"), mesh.name)
        print("PAIR OK", record.relative_to(ROOT))

    scan, observed, mask = load_scan(examples / "synthetic-limb" / "partial-a.json")
    radii = RadialMLP().predict(observed, mask, scan["length_mm"])
    if radii.shape != (16, 16):
        raise ValueError(f"Unexpected model output shape: {radii.shape}")
    print(f"PASS: {len(records)} metadata/OBJ pairs and 16x16 inference")


if __name__ == "__main__":
    main()
