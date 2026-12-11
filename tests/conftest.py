import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def sample_dxf(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("dxf") / "sample-subdivision.dxf"
    subprocess.run([sys.executable, str(ROOT / "examples" / "make_sample_dxf.py"), str(out)], check=True,
                   capture_output=True)
    return out


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    """Keep settings and the workspace inside the test's temp folder."""
    from pwater import settings as S
    monkeypatch.setattr(S, "DIR", tmp_path / ".pwater")
    monkeypatch.setattr(S, "FILE", tmp_path / ".pwater" / "settings.json")
    monkeypatch.setattr(S, "default_workspace", lambda: tmp_path / "ws")
