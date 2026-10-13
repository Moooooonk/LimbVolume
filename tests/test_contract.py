"""Regression tests for fixture geometry, units, bounds and comparison."""

import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.check_examples import (  # noqa: E402
    EXAMPLES, SCHEMA, check_pair, check_structure, compare_records,
    read_obj, signed_volume_mm3, validate_cuboid,
)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.metadata = json.loads((EXAMPLES / "box-a.json").read_text(encoding="utf-8"))
        self.vertices, self.faces = read_obj(EXAMPLES / "box-a.obj")

    def test_both_pairs_have_expected_analytic_volumes(self):
        for name, expected in (("box-a", 1000), ("box-b", 1100)):
            with self.subTest(name=name):
                _, actual = check_pair(EXAMPLES / f"{name}.json")
                self.assertAlmostEqual(actual, expected)

    def test_comparison_is_100_ml_and_10_percent(self):
        first, _ = check_pair(EXAMPLES / "box-a.json")
        second, _ = check_pair(EXAMPLES / "box-b.json")
        self.assertEqual(compare_records(first, second), (100, 10))

    def test_volume_survives_translation(self):
        translated = [tuple(p[i] + (1000000, -2000000, 3000000)[i] for i in range(3)) for p in self.vertices]
        self.assertAlmostEqual(signed_volume_mm3(translated, self.faces), 1000000)

    def test_wrong_coordinate_unit_is_rejected(self):
        self.metadata["mesh"]["unit"] = "m"
        with self.assertRaisesRegex(ValueError, "expected 'mm'"):
            check_structure(self.metadata, SCHEMA)

    def test_obj_path_traversal_is_rejected(self):
        self.metadata["mesh"]["file"] = "../box-a.obj"
        with self.assertRaisesRegex(ValueError, "invalid format"):
            check_structure(self.metadata, SCHEMA)

    def test_missing_boundary_face_is_rejected(self):
        # Keep the count at 12 to exercise duplicate-face and closure checks.
        broken = self.faces[:-1] + [self.faces[0]]
        with self.assertRaisesRegex(ValueError, "duplicate triangle"):
            validate_cuboid(self.metadata, self.vertices, broken)

    def test_open_surface_is_rejected(self):
        # Replace one top face by a different triangle, leaving some edges open.
        broken = self.faces.copy()
        broken[-1] = (0, 6, 3)
        with self.assertRaisesRegex(ValueError, "surface must be closed"):
            validate_cuboid(self.metadata, self.vertices, broken)

    def test_reversed_face_is_rejected(self):
        broken = self.faces.copy()
        broken[0] = tuple(reversed(broken[0]))
        with self.assertRaisesRegex(ValueError, "winding"):
            validate_cuboid(self.metadata, self.vertices, broken)

    def test_wrong_roi_is_rejected(self):
        self.metadata["roi"]["upper_mm"] = 90
        with self.assertRaisesRegex(ValueError, "OBJ and ROI bounds differ"):
            validate_cuboid(self.metadata, self.vertices, self.faces)

    def test_wrong_volume_is_rejected(self):
        self.metadata["volume"]["value"] = 1
        with self.assertRaisesRegex(ValueError, "JSON volume differs"):
            validate_cuboid(self.metadata, self.vertices, self.faces)

    def test_nonfinite_vertex_is_rejected(self):
        self.vertices[0] = (float("nan"), 0, 0)
        with self.assertRaisesRegex(ValueError, "finite"):
            validate_cuboid(self.metadata, self.vertices, self.faces)

    def test_scaled_mesh_is_rejected(self):
        scaled = [tuple(c / 1000 for c in p) for p in self.vertices]
        with self.assertRaisesRegex(ValueError, "OBJ bounds differ"):
            validate_cuboid(self.metadata, scaled, self.faces)

    def test_comparison_rejects_different_roi(self):
        other = copy.deepcopy(self.metadata)
        other["roi"]["id"] = "different-section"
        with self.assertRaisesRegex(ValueError, "records differ in roi"):
            compare_records(self.metadata, other)

    def test_missing_required_metadata_is_rejected(self):
        del self.metadata["volume"]["unit"]
        with self.assertRaisesRegex(ValueError, "missing fields"):
            check_structure(self.metadata, SCHEMA)

    def test_unexpected_metadata_is_rejected(self):
        self.metadata["patient_name"] = "synthetic-test-value"
        with self.assertRaisesRegex(ValueError, "unknown fields"):
            check_structure(self.metadata, SCHEMA)

    def test_invalid_timestamp_is_rejected(self):
        self.metadata["recorded_at"] = "2026-13-10T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "timestamp"):
            check_structure(self.metadata, SCHEMA)


if __name__ == "__main__":
    unittest.main()
