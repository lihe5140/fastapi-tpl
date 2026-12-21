#!/usr/bin/env bash
# Run against a new, disposable MySQL database and Redis instance.
set -euo pipefail
cd "$(dirname "$0")/../backend"
case "${DATABASE_NAME:?supply an empty, disposable test database}" in tpl_check_*) ;; *) exit 2 ;; esac
export APP_ENV_FILE="${APP_ENV_FILE:?set an explicit test env file}"
python_bin="$PWD/.venv/bin/python"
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
"$python_bin" -m unittest discover -s tests
"$python_bin" -m alembic upgrade head
"$python_bin" -m scripts.seed_data --fresh-install
if "$python_bin" -m scripts.sync_resources --check-only >/dev/null; then
    echo "Expected drift before initial sync" >&2
    exit 1
fi
"$python_bin" -m scripts.sync_resources
"$python_bin" -m scripts.sync_resources --check-only
"$python_bin" -m tests.resource_sync
"$python_bin" -c 'import asyncio; from scripts.create_admin import create_admin; asyncio.run(create_admin("smoke_owner","Owner-test-only",None))'
"$python_bin" -m alembic upgrade head
"$python_bin" -m alembic check

test_files="$(mktemp -d)"
export STORAGE_LOCAL_ROOT="$test_files/uploads" AVATAR_DIR="$test_files/legacy" STORAGE_DEFAULT=local
export STORAGE_LOCAL_INSTANCES="{\"archive\":\"$test_files/archive\"}"
port="${SMOKE_PORT:-18236}"
export MAIL_ENCRYPTION_KEY="$("$python_bin" -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
export SMTP_ALLOWED_ENDPOINTS='["localhost:1465"]'
export SMOKE_ORIGIN="http://127.0.0.1:$port"
"$python_bin" -m uvicorn app.main:app --host 127.0.0.1 --port "$port" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true; wait "$server_pid" || true; rm -rf -- "$test_files"' EXIT
for _ in {1..40}; do
    kill -0 "$server_pid"
    if curl -fsS "$SMOKE_ORIGIN/health/ready" >/dev/null 2>&1; then break; fi
    sleep 1
done
"$python_bin" tests/release_smoke.py
