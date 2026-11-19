"""Copy the shared synthetic model and input into iOS resource directories."""

import argparse
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="합성 모델과 입력을 iOS 리소스에 복사합니다.")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "ios" / "LimbVolumeApp" / "Resources",
        help="앱 리소스 출력 폴더",
    )
    parser.add_argument(
        "--fixtures-output",
        type=Path,
        default=ROOT / "ios" / "LimbVolumeCore" / "Tests" / "LimbVolumeCoreTests" / "Fixtures",
        help="Swift 코어 테스트 리소스 출력 폴더",
    )
    args = parser.parse_args()
    sources = {
        "demo-model.json": ROOT / "ai" / "artifacts" / "demo-model.json",
        "golden.json": ROOT / "ai" / "artifacts" / "golden.json",
        "partial-a.json": ROOT / "examples" / "synthetic-limb" / "partial-a.json",
    }
    for source in sources.values():
        if not source.is_file():
            parser.error(f"입력 파일을 찾을 수 없습니다: {source}")

    destinations = (
        (args.output, tuple(sources)),
        (args.fixtures_output, ("demo-model.json", "golden.json")),
    )
    for directory, names in destinations:
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            destination = directory / name
            if sources[name].resolve() != destination.resolve():
                shutil.copy2(sources[name], destination)
            print(f"Copied: {destination}")


if __name__ == "__main__":
    main()
