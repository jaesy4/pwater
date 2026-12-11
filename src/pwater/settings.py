"""User settings (~/.pwater/settings.json)."""
from __future__ import annotations

import json
import os
from pathlib import Path

DIR = Path.home() / ".pwater"
FILE = DIR / "settings.json"


def default_workspace() -> Path:
    docs = Path.home() / "Documents"
    return (docs if docs.exists() else Path.home()) / "pwater-projects"


def load() -> dict:
    data = {}
    if FILE.exists():
        try:
            data = json.loads(FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    data.setdefault("workspace", str(default_workspace()))
    data.setdefault("prepared_by", "")
    data.setdefault("checked_by", "")
    return data


def save(data: dict) -> dict:
    DIR.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(FILE, 0o600)
    except OSError:
        pass
    return data


def workspace() -> Path:
    ws = Path(load()["workspace"]).expanduser()
    ws.mkdir(parents=True, exist_ok=True)
    return ws
