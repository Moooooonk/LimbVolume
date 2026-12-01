"""Check the six public measurement examples and the bundled inference model."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ai.infer import RadialMLP
from ai.reconstruct import load_scan
from shared.validation import validate_pair


def main():
    examples = ROOT / "examples"
    meshes = sorted(examples.rglob("*.obj"))
    if not meshes:
        raise ValueError("No OBJ examples found")
    for mesh in meshes:
        record = mesh.with_suffix(".json")
        metadata = json.loads(record.read_text(encoding="utf-8"))
        validate_pair(metadata, mesh.read_text(encoding="utf-8"), mesh.name)
        print("PAIR OK", record.relative_to(ROOT))

    scan, observed, mask = load_scan(examples / "synthetic-limb" / "partial-a.json")
    radii = RadialMLP().predict(observed, mask, scan["length_mm"])
    if radii.shape != (16, 16):
        raise ValueError(f"Unexpected model output shape: {radii.shape}")
    print(f"PASS: {len(meshes)} metadata/OBJ pairs and 16x16 inference")


if __name__ == "__main__":
    main()
