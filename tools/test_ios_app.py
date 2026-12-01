"""Run the hosted app tests in an available iPhone simulator."""

import argparse
import json
from pathlib import Path
import platform
import subprocess

IOS = Path(__file__).resolve().parents[1] / "ios"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", help="Installed iPhone simulator UDID")
    args = parser.parse_args()
    if platform.system() != "Darwin":
        parser.exit(1, "macOS와 Xcode가 설치된 환경에서 실행하세요.\n")

    inventory = subprocess.check_output(
        ["xcrun", "simctl", "list", "devices", "available", "--json"], text=True
    )
    devices = json.loads(inventory)["devices"]
    phones = [
        device for runtime, group in devices.items() if ".iOS-" in runtime
        for device in group if device["name"].startswith("iPhone")
    ]
    if args.device:
        phones = [phone for phone in phones if phone["udid"] == args.device]
    if not phones:
        parser.error("사용 가능한 iPhone 시뮬레이터와 지정한 UDID를 확인하세요.")
    device = phones[0]
    subprocess.run(["xcrun", "simctl", "bootstatus", device["udid"], "-b"], check=True)
    subprocess.run([
        "xcodebuild", "-project", "LimbVolume.xcodeproj", "-scheme", "LimbVolume",
        "-destination", f"platform=iOS Simulator,id={device['udid']}",
        "-parallel-testing-enabled", "NO", "CODE_SIGNING_ALLOWED=NO", "test",
    ], cwd=IOS, check=True)


if __name__ == "__main__":
    main()
