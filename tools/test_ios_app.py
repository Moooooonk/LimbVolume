"""Build the iOS app and run its host tests on an iPhone simulator."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


IOS_DIR = Path(__file__).resolve().parents[1] / "ios"


def select_device(inventory, requested_id):
    candidates = []
    for runtime, devices in inventory["devices"].items():
        match = re.search(r"\.iOS-(\d+(?:-\d+)*)$", runtime)
        if not match:
            continue
        version = tuple(map(int, match.group(1).split("-")))
        if version < (17,):
            continue
        for device in devices:
            device_type = device.get("deviceTypeIdentifier", "").split(".")[-1]
            if not (device_type or device["name"]).startswith("iPhone"):
                continue
            if device.get("isAvailable", True):
                candidates.append((version, device))

    if requested_id:
        for _, device in candidates:
            if device["udid"].casefold() == requested_id.casefold():
                return device
        raise SystemExit(f"사용 가능한 iOS 17 이상 iPhone 시뮬레이터에서 {requested_id}를 찾을 수 없습니다.")
    if not candidates:
        raise SystemExit("Xcode에서 iOS 17 이상 런타임과 iPhone 시뮬레이터를 설치하세요.")
    return max(candidates, key=lambda candidate: candidate[0])[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", metavar="UDID", help="테스트할 iPhone 시뮬레이터의 UDID")
    args = parser.parse_args()
    if sys.platform != "darwin":
        raise SystemExit("앱 테스트는 Xcode를 설치한 macOS에서 실행하세요.")

    inventory = subprocess.check_output(["xcrun", "simctl", "list", "devices", "available", "--json"])
    device = select_device(json.loads(inventory), args.device)
    udid = device["udid"]
    print(f"iPhone simulator: {device['name']} ({udid})", flush=True)
    subprocess.run(["xcodegen", "generate"], cwd=IOS_DIR, check=True)
    subprocess.run(["xcrun", "simctl", "bootstatus", udid, "-b"], check=True)
    subprocess.run([
        "xcodebuild", "-project", "LimbVolume.xcodeproj", "-scheme", "LimbVolume",
        "-destination", f"platform=iOS Simulator,id={udid}",
        "-parallel-testing-enabled", "NO", "CODE_SIGNING_ALLOWED=NO", "test",
    ], cwd=IOS_DIR, check=True)


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as error:
        raise SystemExit(f"실행 도구 {error.filename}을 찾을 수 없습니다. Xcode 및 XcodeGen 설치 상태를 확인하세요.") from None
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from None
