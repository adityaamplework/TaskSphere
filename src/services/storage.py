"""Atomic JSON file read/write utilities for TaskSphere."""

import json
import os
import tempfile
from typing import Any


def read_json_list(file_path: str) -> list:
    """Read a JSON list from disk, returning empty list on missing/invalid file."""
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def write_json_atomic(file_path: str, payload: Any) -> None:
    """Write JSON atomically via a temp file and os.replace."""
    parent = os.path.dirname(os.path.abspath(file_path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp_path, file_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
