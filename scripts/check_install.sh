#!/usr/bin/env bash
# Run against a new, disposable MySQL database and Redis instance.
set -euo pipefail
cd "$(dirname "$0")/../backend"
case "${DATABASE_NAME:?supply an empty, disposable test database}" in tpl_check_*) ;; *) exit 2 ;; esac
export APP_ENV_FILE="${APP_ENV_FILE:?set an explicit test env file}"
python_bin="$PWD/.venv/bin/python"
source_dir="$PWD"
if [[ $# -eq 1 ]]; then source_dir="$(cd "$1" && pwd)"; fi
# Refuse to mutate a populated database, including a repeated CI job.
"$python_bin" - <<'PY'
import asyncio
from sqlalchemy import text
from app.database.session import engine
async def check():
    async with engine.connect() as db:
        if (await db.execute(text("SHOW TABLES"))).first():
            raise SystemExit("Release verification requires an empty database")
    await engine.dispose()
asyncio.run(check())
PY
(
    cd "$source_dir"
    "$python_bin" -m alembic upgrade head
    if [[ $# -eq 1 ]]; then
        "$python_bin" -c 'import asyncio; from scripts.seed_data import seed_data; asyncio.run(seed_data())'
    else
        "$python_bin" -m scripts.seed_data --fresh-install
    fi
    "$python_bin" -c 'import asyncio; from scripts.create_admin import create_admin; asyncio.run(create_admin("smoke_owner","Owner-test-only",None))'
)
if [[ $# -eq 1 ]]; then
    "$python_bin" - <<'PY'
import asyncio
from sqlalchemy import text
from app.database.session import engine
async def customize():
    async with engine.begin() as db:
        await db.execute(text("UPDATE admin_menu SET name='企业菜单' WHERE code='admin'"))
        await db.execute(text("DELETE FROM casbin_rule WHERE v0='operator' AND v2='POST'"))
        await db.execute(text("CREATE TABLE enterprise_example (id INT PRIMARY KEY)"))
        await db.execute(text("INSERT INTO enterprise_example VALUES (42)"))
    await engine.dispose()
asyncio.run(customize())
PY
fi
"$python_bin" -m alembic upgrade head
"$python_bin" -m alembic upgrade head
if [[ $# -eq 1 ]]; then
    "$python_bin" - <<'PY'
import asyncio
from sqlalchemy import text
from app.database.session import engine
async def verify():
    async with engine.connect() as db:
        assert await db.scalar(text("SELECT name FROM admin_menu WHERE code='admin'")) == "企业菜单"
        assert await db.scalar(text("SELECT COUNT(*) FROM casbin_rule WHERE v0='operator' AND v2='POST'")) == 0
        assert await db.scalar(text("SELECT id FROM enterprise_example")) == 42
    await engine.dispose()
asyncio.run(verify())
PY
fi
port="${SMOKE_PORT:-18236}"
export SMOKE_ORIGIN="http://127.0.0.1:$port"
"$python_bin" -m uvicorn app.main:app --host 127.0.0.1 --port "$port" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true; wait "$server_pid" || true' EXIT
for _ in {1..40}; do
    kill -0 "$server_pid"
    if curl -fsS "$SMOKE_ORIGIN/health/ready" >/dev/null 2>&1; then break; fi
    sleep 1
done
"$python_bin" tests/release_smoke.py
