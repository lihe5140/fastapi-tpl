#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
env_file=${TPL_ENV_FILE:-$root/deploy/.env}
if [[ ${1:-} == configure ]]; then
    python3 - "$root/deploy/.env.example" "$env_file" <<'PY'
import base64, secrets, sys
with open(sys.argv[1]) as template, open(sys.argv[2], 'x') as dest:
    for line in template:
        key = (base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
               if line.startswith('MAIL_ENCRYPTION_KEY=') else secrets.token_hex(32))
        dest.write(line.replace('=GENERATE', '=' + key))
PY
    exit
fi
if [[ ! -s $env_file ]] || grep -q '=GENERATE' "$env_file"; then
    echo '请先执行 deploy/manage.sh configure' >&2
    exit 1
fi
dc() { docker compose --env-file "$env_file" -f "$root/compose.yaml" "$@"; }
api() { dc run --rm -T --no-deps api "$@"; }
dependencies() { dc up -d --wait db cache; }
start() { dc up -d --wait --force-recreate --no-deps api; dc up -d --wait --force-recreate --no-deps web; }
check() {
    api alembic check
    api python -m scripts.sync_resources --check-only
}
admin() {
    local opts=()
    if [[ ! -t 0 ]]; then opts=(-T); fi
    dc run --rm --no-deps "${opts[@]}" api python -m scripts.create_admin --username "${1:-admin}"
}
empty_target() {
    local tables
    tables=$(dc exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" "$MYSQL_DATABASE" -Nse "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()"')
    [[ $tables == 0 ]] || { echo '目标库非空，停止操作' >&2; exit 1; }
    [[ $(dc exec -T cache redis-cli DBSIZE) == 0 ]] || { echo 'Redis 非空，停止操作' >&2; exit 1; }
    api python -c '
from pathlib import Path
if any(any(Path("/data", name).iterdir()) for name in ("uploads", "avatars")):
    raise SystemExit("文件目录非空，停止操作")
'
}
snapshot() {
    local dir
    dir=$(mktemp -d "${TPL_BACKUP_DIR:-$root/deploy/backups}/$(date +%Y%m%d-%H%M%S)-XXXXXX")
    dc stop web api
    dc exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysqldump --no-tablespaces --single-transaction -u"$MYSQL_USER" "$MYSQL_DATABASE"' > "$dir/db.sql"
    api tar -C /data -cf - uploads avatars > "$dir/files.tar"
    api python -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])' > "$dir/VERSION"
    (cd "$dir"; sha256sum db.sql files.tar VERSION > SHA256SUMS)
    echo "备份完成 $dir"
}
case "${1:-}" in
    install)
        exec 3<&0 </dev/null
        dc build
        dependencies
        empty_target
        api alembic upgrade head
        api python -m scripts.seed_data --fresh-install
        api python -m scripts.sync_resources
        check
        admin "${2:-admin}" <&3 3<&-
        start ;;
    admin) admin "${2:-admin}" ;;
    check) check ;;
    up) dependencies; check; start ;;
    status) dc ps ;;
    backup|upgrade)
        mkdir -p "${TPL_BACKUP_DIR:-$root/deploy/backups}"
        dc exec -T db true
        snapshot
        if [[ $1 == backup ]]; then
            dc start --wait api web
        else
            dc build
            api alembic upgrade head
            api python -m scripts.seed_asset_categories
            check
            start
        fi ;;
    approve-resources)
        api python -m scripts.sync_resources
        check
        start ;;
    restore)
        dir=${2:?请指定可信备份目录}
        (cd "$dir"; sha256sum -c SHA256SUMS)
        cmp "$dir/VERSION" "$root/VERSION"
        dc build
        dependencies
        empty_target
        dc exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < "$dir/db.sql"
        api tar -C /data --no-same-owner -xf - < "$dir/files.tar"
        check
        start ;;
    *) echo 'deploy/manage.sh configure|install [username]|admin [username]|up|status|check|backup|upgrade|approve-resources|restore DIR'; exit 2 ;;
esac
