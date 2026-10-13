"""Check the two hand-authored cuboid fixtures using only Python's stdlib.

This implements the rules used by our initial fixtures, not a general-purpose
JSON Schema validator. It does not evaluate scan quality or AI accuracy.
"""

from collections import Counter
from datetime import datetime
from itertools import product
import json
import math
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "synthetic-box"
SCHEMA = json.loads(
    (ROOT / "schemas" / "measurement.schema.json").read_text(encoding="utf-8")
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_structure(value, rule, path="$"):
    """Check the structural keywords present in the initial metadata schema."""
    kind = rule.get("type")
    if kind == "object":
        require(isinstance(value, dict), f"{path}: expected object")
        properties = rule["properties"]
        missing = set(rule.get("required", [])) - value.keys()
        require(not missing, f"{path}: missing fields {sorted(missing)}")
        if rule.get("additionalProperties") is False:
            extra = value.keys() - properties.keys()
            require(not extra, f"{path}: unknown fields {sorted(extra)}")
        for name, child in value.items():
            if name in properties:
                check_structure(child, properties[name], f"{path}.{name}")
    elif kind == "array":
        require(isinstance(value, list), f"{path}: expected array")
        require(len(value) >= rule.get("minItems", 0), f"{path}: too few items")
        require(len(value) <= rule.get("maxItems", math.inf), f"{path}: too many items")
        for index, child in enumerate(value):
            check_structure(child, rule["items"], f"{path}[{index}]")
    elif kind == "string":
        require(isinstance(value, str), f"{path}: expected string")
        require(len(value) >= rule.get("minLength", 0), f"{path}: string too short")
        if "pattern" in rule:
            require(re.search(rule["pattern"], value) is not None, f"{path}: invalid format")
        if rule.get("format") == "date-time":
            require(value.endswith("Z"), f"{path}: use a UTC timestamp ending in Z")
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(f"{path}: invalid timestamp") from exc
    elif kind == "number":
        require(type(value) in (int, float), f"{path}: expected number")
        require(math.isfinite(value), f"{path}: number must be finite")
        if "exclusiveMinimum" in rule:
            require(value > rule["exclusiveMinimum"], f"{path}: value too small")
    elif kind == "boolean":
        require(type(value) is bool, f"{path}: expected boolean")
    else:
        raise ValueError(f"{path}: unsupported rule type {kind!r}")
    if "const" in rule:
        require(value == rule["const"], f"{path}: expected {rule['const']!r}")
    if "enum" in rule:
        require(value in rule["enum"], f"{path}: unexpected value {value!r}")


def read_obj(path):
    """Read the simple vertex/triangular-face OBJ subset used by the fixtures."""
    vertices, faces = [], []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        words = line.split()
        if not words or words[0].startswith("#") or words[0] == "o":
            continue
        if words[0] == "v" and len(words) == 4:
            vertices.append(tuple(float(word) for word in words[1:]))
        elif words[0] == "f" and len(words) == 4:
            faces.append(tuple(int(word) - 1 for word in words[1:]))
        else:
            raise ValueError(f"{path.name}:{number}: unsupported OBJ record")
    return vertices, faces


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def signed_volume_mm3(vertices, faces):
    # Subtract a reference vertex to reduce sensitivity to large translations.
    origin = vertices[0]
    local = [tuple(p[i] - origin[i] for i in range(3)) for p in vertices]
    terms = []
    for i, j, k in faces:
        normal = cross(local[j], local[k])
        terms.append(sum(local[i][axis] * normal[axis] for axis in range(3)) / 6)
    return math.fsum(terms)


def validate_cuboid(metadata, vertices, faces):
    """Validate the synthetic cuboid contract and return its mesh volume (mL)."""
    check_structure(metadata, SCHEMA)
    require(metadata["body_site"] == "test_object", "fixture must use test_object")
    require(metadata["side"] == "not_applicable", "fixture side must be not_applicable")
    require(metadata["provenance"]["data_kind"] == "synthetic", "fixture must be synthetic")
    require(metadata["reconstruction"]["method"] == "analytic_reference", "fixture must be analytic")
    require(metadata["volume"]["source"] == "analytic_reference", "fixture volume must be analytic")
    require("shape" in metadata, "fixture shape is required")
    require(len(vertices) == 8 and len(faces) == 12, "cuboid needs 8 vertices and 12 triangles")
    require(all(math.isfinite(c) for p in vertices for c in p), "OBJ coordinates must be finite")
    require(len(set(vertices)) == 8, "cuboid vertices must be distinct")

    width, height, depth = metadata["shape"]["dimensions_mm"]
    expected_vertices = set(product((0, width), (0, height), (0, depth)))
    require(set(vertices) == expected_vertices, "OBJ bounds differ from metadata dimensions")
    roi = metadata["roi"]
    require(roi["lower_mm"] < roi["upper_mm"], "ROI bounds must be increasing")
    require(roi["lower_mm"] == 0 and roi["upper_mm"] == height, "OBJ and ROI bounds differ")

    edges = Counter()
    directions = Counter()
    triangles = set()
    for triangle in faces:
        require(len(set(triangle)) == 3, "face repeats a vertex")
        require(all(0 <= index < len(vertices) for index in triangle), "face index is out of range")
        key = tuple(sorted(triangle))
        require(key not in triangles, "duplicate triangle")
        triangles.add(key)
        a, b, c = [vertices[index] for index in triangle]
        ab = tuple(b[i] - a[i] for i in range(3))
        ac = tuple(c[i] - a[i] for i in range(3))
        require(any(component != 0 for component in cross(ab, ac)), "zero-area triangle")
        for first, second in zip(triangle, triangle[1:] + triangle[:1]):
            edge = tuple(sorted((first, second)))
            edges[edge] += 1
            directions[edge] += 1 if first < second else -1
    require(all(count == 2 for count in edges.values()), "surface must be closed: each edge needs two faces")
    require(all(direction == 0 for direction in directions.values()), "face winding must agree across edges")
    require(len(vertices) - len(edges) + len(faces) == 2, "cuboid topology is invalid")

    signed_volume = signed_volume_mm3(vertices, faces)
    require(signed_volume > 0, "face winding must point outward")
    actual_ml = signed_volume / 1000
    analytic_ml = width * height * depth / 1000
    require(math.isclose(actual_ml, analytic_ml, rel_tol=1e-12), "mesh volume differs from analytic cuboid volume")
    require(math.isclose(actual_ml, metadata["volume"]["value"], rel_tol=1e-12), "JSON volume differs from mesh")
    return actual_ml


def check_pair(json_path):
    metadata = json.loads(json_path.read_text(encoding="utf-8"))
    check_structure(metadata, SCHEMA)
    mesh_path = json_path.parent / metadata["mesh"]["file"]
    require(mesh_path.resolve().parent == json_path.parent.resolve(), "mesh must be in the metadata folder")
    require(mesh_path.is_file(), f"missing mesh: {mesh_path.name}")
    vertices, faces = read_obj(mesh_path)
    return metadata, validate_cuboid(metadata, vertices, faces)


def compare_records(first, second):
    for name in ("object_id", "body_site", "side", "roi", "coordinate_system"):
        require(first[name] == second[name], f"records differ in {name}")
    require(first["volume"]["unit"] == second["volume"]["unit"] == "mL", "volume units differ")
    baseline = first["volume"]["value"]
    require(baseline > 0, "baseline volume must be positive")
    difference = second["volume"]["value"] - baseline
    return difference, difference / baseline * 100


def main():
    first, first_ml = check_pair(EXAMPLES / "box-a.json")
    second, second_ml = check_pair(EXAMPLES / "box-b.json")
    difference, percent = compare_records(first, second)
    print(f"box-a: {first_ml:g} mL; box-b: {second_ml:g} mL")
    print(f"change: {difference:+g} mL ({percent:+g}%)")
    print("PASS: synthetic metadata, OBJ geometry, units, ROI and volume checks")


if __name__ == "__main__":
    main()
