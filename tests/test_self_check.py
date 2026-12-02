"""An incomplete example bundle must fail the same check users run after setup."""

import shutil
from pathlib import Path

import pytest

from tools import self_check


@pytest.mark.parametrize("missing", [
    ("complete-b.obj",),
    ("complete-b.json",),
    ("complete-b.json", "complete-b.obj"),
])
def test_self_check_reports_missing_required_example(tmp_path, monkeypatch, missing):
    examples = tmp_path / "examples"
    shutil.copytree(self_check.ROOT / "examples", examples)
    for filename in missing:
        (examples / "synthetic-limb" / filename).unlink()
    monkeypatch.setattr(self_check, "ROOT", tmp_path)

    with pytest.raises(FileNotFoundError) as error:
        self_check.main()
    assert Path(error.value.filename) == examples / "synthetic-limb" / missing[0]
