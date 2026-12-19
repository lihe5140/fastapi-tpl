#!/usr/bin/env python3
"""Ensure all installable parts use the same template release version."""

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    with (ROOT / "backend" / "pyproject.toml").open("rb") as file:
        backend = tomllib.load(file)["project"]["version"]
    frontend = json.loads(
        (ROOT / "frontend-admin" / "package.json").read_text(encoding="utf-8")
    )["version"]

    versions = {
        "VERSION": expected,
        "backend/pyproject.toml": backend,
        "frontend-admin/package.json": frontend,
    }
    mismatches = {name: value for name, value in versions.items() if value != expected}
    if mismatches:
        details = ", ".join(f"{name}={value}" for name, value in versions.items())
        print(f"Template version mismatch: {details}")
        return 1

    print(f"Template version is consistent: {expected}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
