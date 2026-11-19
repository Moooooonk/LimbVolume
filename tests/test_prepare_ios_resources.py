"""Exercise resource preparation through its CLI in an isolated checkout."""

from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
APP_RESOURCES = Path("ios/LimbVolumeApp/Resources")
CORE_FIXTURES = Path("ios/LimbVolumeCore/Tests/LimbVolumeCoreTests/Fixtures")


@pytest.fixture
def checkout(tmp_path):
    script = tmp_path / "tools" / "prepare_ios_resources.py"
    script.parent.mkdir()
    shutil.copyfile(ROOT / "tools" / script.name, script)
    for relative in (
        "ai/artifacts/demo-model.json",
        "ai/artifacts/golden.json",
        "examples/synthetic-limb/partial-a.json",
    ):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    return tmp_path


def run_preparation(checkout, *arguments):
    return subprocess.run(
        [sys.executable, str(checkout / "tools" / "prepare_ios_resources.py"), *arguments],
        cwd=checkout,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def test_default_targets_match_shared_resources_and_support_repeat_runs(checkout):
    for _ in range(2):
        result = run_preparation(checkout)
        assert result.returncode == 0, result.stderr
        for name in ("demo-model.json", "golden.json"):
            expected = (checkout / "ai" / "artifacts" / name).read_bytes()
            assert (checkout / APP_RESOURCES / name).read_bytes() == expected
            assert (checkout / CORE_FIXTURES / name).read_bytes() == expected
        assert (checkout / APP_RESOURCES / "partial-a.json").read_bytes() == (
            checkout / "examples" / "synthetic-limb" / "partial-a.json"
        ).read_bytes()


def test_custom_targets_receive_files_without_creating_default_targets(checkout):
    app = checkout / "custom app"
    fixtures = checkout / "custom fixtures"
    result = run_preparation(checkout, "--output", str(app), "--fixtures-output", str(fixtures))
    assert result.returncode == 0, result.stderr
    assert {p.name for p in app.iterdir()} == {"demo-model.json", "golden.json", "partial-a.json"}
    assert {p.name for p in fixtures.iterdir()} == {"demo-model.json", "golden.json"}
    assert (app / "demo-model.json").read_bytes() == (fixtures / "demo-model.json").read_bytes()
    assert (app / "golden.json").read_bytes() == (fixtures / "golden.json").read_bytes()
    assert not (checkout / APP_RESOURCES).exists()
    assert not (checkout / CORE_FIXTURES).exists()


def test_missing_input_preserves_existing_resources(checkout):
    (checkout / "examples" / "synthetic-limb" / "partial-a.json").unlink()
    for relative in (APP_RESOURCES, CORE_FIXTURES):
        directory = checkout / relative
        directory.mkdir(parents=True)
        (directory / "demo-model.json").write_bytes(b"existing-model")
    result = run_preparation(checkout)
    assert result.returncode != 0
    assert "partial-a.json" in result.stderr
    for relative in (APP_RESOURCES, CORE_FIXTURES):
        assert (checkout / relative / "demo-model.json").read_bytes() == b"existing-model"
        assert not (checkout / relative / "golden.json").exists()
