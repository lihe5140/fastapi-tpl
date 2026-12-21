#!/usr/bin/env bash
# Portable checks for a prepared Linux runner. See docs/stage_checks.md.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check_versions.py
cd backend

static_checks() {
    uv run --no-sync --with ruff==0.17.8 ruff check --config pyproject.toml app migrations scripts tests ../examples/enterprise
    uv run --no-sync --with mypy==2.5.0 mypy app
    uv run --no-sync python -m scripts.check_baseline
}
enterprise_checks() {
    CHECK_UI=1 uv run --no-sync --with pymysql==1.1.2 python ../examples/enterprise/drill.py "$@"
}
case "${1:-all}" in
    static) static_checks ;;
    upgrade) enterprise_checks ;;
    all)
        static_checks
        enterprise_checks --install-only
        (
            cd ../frontend-admin
            pnpm run tsc
            pnpm run biome:lint
            pnpm run test
            pnpm run build
        )
        enterprise_checks
        ;;
    *) echo 'Usage: scripts/check_stages.sh [static|upgrade|all]' >&2; exit 2 ;;
esac
