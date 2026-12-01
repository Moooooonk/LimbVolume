"""Reconstruct the paired synthetic scans and compare them through the local API."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ai.reconstruct import reconstruct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, help="New directory for this run")
    args = parser.parse_args()
    if urlparse(args.api).hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("시연 서버의 로컬 주소를 지정하세요.")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    output = args.output or ROOT / "outputs" / f"demo-{timestamp}"
    ids = []
    with httpx.Client(base_url=args.api, timeout=30, trust_env=False) as client:
        client.get("/api/health").raise_for_status()
        output.mkdir(parents=True, exist_ok=False)
        for sample in ("a", "b"):
            identifier = f"demo-{timestamp}-{sample}"
            scan = ROOT / "examples" / "synthetic-limb" / f"partial-{sample}.json"
            metadata, _ = reconstruct(scan, output, measurement_id=identifier)
            mesh = output / metadata["mesh"]["file"]
            record = output / f"{identifier}.json"
            response = client.post("/api/records", files={
                "metadata": (record.name, record.read_bytes(), "application/json"),
                "mesh": (mesh.name, mesh.read_bytes(), "text/plain"),
            })
            response.raise_for_status()
            ids.append(response.json()["measurement_id"])

        pair = {"baseline": ids[0], "current": ids[1]}
        comparison = client.get("/api/compare", params=pair).raise_for_status().json()
        csv_data = client.get("/api/compare.csv", params=pair).raise_for_status().content
        (output / "comparison.csv").write_bytes(csv_data)
        result = json.dumps(comparison, indent=2, ensure_ascii=False)
        (output / "comparison.json").write_text(result + "\n", encoding="utf-8")
        print(result)
        print(f"Files: {output}")


if __name__ == "__main__":
    main()
