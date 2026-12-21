"""Compare public contract fingerprints only. Never persist database rows or secrets."""

import argparse
import json
import os
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

BASELINE = Path("tests/template_contract.json")


def main() -> None:
    # 公共契约只比较逻辑结构。物理表名由各部署的 alembic check 校验。
    os.environ["DATABASE_TABLE_PREFIX"] = ""
    from scripts.check_contract import code_contract, digest

    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    (head,) = ScriptDirectory.from_config(Config("alembic.ini")).get_heads()
    contract = code_contract()
    data = {
        "version": Path("../VERSION").read_text().strip(),
        "head": head,
        "env_keys": sorted(
            line.split("=", 1)[0].strip()
            for line in Path("env/.env.dev.example").read_text().splitlines()
            if "=" in line and not line.lstrip().startswith("#")
        ),
        "fingerprints": {key: digest(value) for key, value in contract.items()},
        "counts": {key: len(contract[key]) for key in ("routes", "resources", "models")},
    }
    if args.write:
        BASELINE.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    expected = json.loads(BASELINE.read_text())
    if expected != data:
        raise SystemExit(
            f"Review baseline drift: {sorted(k for k in data if data[k] != expected.get(k))}"
        )
    print(head, data["counts"])


if __name__ == "__main__":
    main()
