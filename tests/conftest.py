from __future__ import annotations

import shutil
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "sample-wiki"


@pytest.fixture
def sample_wiki(tmp_path: Path) -> Path:
    dst = tmp_path / "sample-wiki"
    shutil.copytree(FIXTURE, dst)
    return dst
