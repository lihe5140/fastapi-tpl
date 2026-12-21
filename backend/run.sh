#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python"
ALEMBIC_BIN="$SCRIPT_DIR/.venv/bin/alembic"
UV_EXECUTABLE="${UV_BIN:-uv}"

info() { printf '[OK] %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }
error() { printf '[ERROR] %s\n' "$*" >&2; }
die() {
  error "$*"
  exit 1
}

resolve_uv() {
  if [[ "$UV_EXECUTABLE" == */* ]]; then
    [[ -x "$UV_EXECUTABLE" ]] || die "uv 不可执行：$UV_EXECUTABLE"
  else
    command -v "$UV_EXECUTABLE" >/dev/null 2>&1 || die "找不到 uv，请先安装并确保它在 PATH 中"
    UV_EXECUTABLE="$(command -v "$UV_EXECUTABLE")"
  fi
}

ensure_python() {
  [[ -x "$PYTHON_BIN" ]] || die "请先运行 uv venv --managed-python 创建 backend/.venv"
  local version
  # Keep the bounds in sync with pyproject.toml and .python-version.
  if ! version="$("$PYTHON_BIN" -c '
import platform
import sys

print(platform.python_version())
supported = (3, 12, 15) <= sys.version_info[:3] < (3, 13)
sys.exit(not (supported and sys.version_info.releaselevel == "final"))
')"; then
    die "backend/.venv 使用 Python ${version:-未知版本}，要求 >=3.12.15,<3.13"
  fi
}

ensure_env() {
  if [[ ! -f "env/.env.dev" ]]; then
    if [[ ! -f "env/.env.dev.example" ]]; then
      die "找不到 env/.env.dev 或 env/.env.dev.example"
    fi
    cp "env/.env.dev.example" "env/.env.dev"
    chmod 600 "env/.env.dev"
    warn "已从示例创建 env/.env.dev；请填写本地配置后重新运行"
    return 1
  fi
  chmod 600 "env/.env.dev"
}

prepare_app() {
  ensure_env || exit 1
  ensure_python
}

run_module() {
  local module="$1"
  shift
  resolve_uv
  "$UV_EXECUTABLE" run \
    --python "$PYTHON_BIN" \
    --no-sync \
    "$PYTHON_BIN" -m "$module" "$@"
}

compile_deps() {
  ensure_python
  resolve_uv
  info "根据 pyproject.toml 锁定依赖到 requirements.txt"
  "$UV_EXECUTABLE" pip compile pyproject.toml \
    --python "$PYTHON_BIN" \
    -o requirements.txt
}

sync_deps() {
  ensure_python
  resolve_uv
  [[ -f requirements.txt ]] || die "缺少 requirements.txt；先运行 ./run.sh compile"
  info "同步依赖到 backend/.venv"
  "$UV_EXECUTABLE" pip sync --python "$PYTHON_BIN" requirements.txt
}

start_dev() {
  prepare_app
  local app_host app_port
  app_host="${APP_HOST:-0.0.0.0}"
  app_port="${APP_PORT:-8000}"
  info "启动 FastAPI；需要本机 MySQL 和 Redis 已运行"
  exec "$PYTHON_BIN" -m uvicorn app.main:app --reload --host "$app_host" --port "$app_port"
}

create_database() {
  prepare_app
  exec "$PYTHON_BIN" -m scripts.create_database
}

revision() {
  prepare_app
  shift
  [[ $# -gt 0 ]] || die '请提供迁移说明，例如：./run.sh revision "add user profile"'
  exec "$ALEMBIC_BIN" revision --autogenerate -m "$*"
}

upgrade() {
  prepare_app
  exec "$ALEMBIC_BIN" upgrade head
}

init() {
  prepare_app
  info "创建本地数据库（如已存在则保留），应用数据库迁移并导入初始数据"
  run_module scripts.create_database
  "$ALEMBIC_BIN" upgrade head
  run_module scripts.seed_data --env=dev
  run_module scripts.sync_resources
}

seed() {
  prepare_app
  shift
  run_module scripts.seed_data "$@"
}

reset() {
  prepare_app
  shift
  [[ $# -eq 0 ]] || die 'reset 不接受参数；要清理的目标固定为 env/.env.dev 中的开发数据库'

  local environment database_name confirmation
  environment="$("$PYTHON_BIN" -c 'from app.core.config import get_settings; print(get_settings().environment)')"
  [[ "$environment" == "dev" ]] || die "拒绝重置：当前 ENVIRONMENT=$environment，reset 仅允许开发环境"
  database_name="$("$PYTHON_BIN" -c 'from app.core.config import get_settings; print(get_settings().database_name)')"

  warn "将删除开发数据库 ${database_name} 中由 Alembic 管理的表和全部数据，然后重建表并导入初始数据。"
  printf '如确认继续，请输入 RESET：'
  read -r confirmation
  [[ "$confirmation" == "RESET" ]] || die "未输入 RESET，已取消。"

  run_module scripts.create_database
  info "删除 Alembic 管理的数据库表"
  "$ALEMBIC_BIN" downgrade base
  info "重新创建数据库表"
  "$ALEMBIC_BIN" upgrade head
  run_module scripts.seed_data --env=dev
  run_module scripts.sync_resources
  info "数据库重建及初始数据导入完成；请运行 ./run.sh admin-create 创建首个管理员。"
}

create_admin() {
  prepare_app
  shift
  [[ $# -gt 0 ]] || die '请传入管理员参数，例如：./run.sh admin-create --username admin'
  exec "$PYTHON_BIN" -m scripts.create_admin "$@"
}

usage() {
  cat <<'EOF'
FastAPI Backend 本地开发命令

用法：
  ./run.sh compile                    生成/更新 requirements.txt
  ./run.sh sync                       将 requirements.txt 同步到 .venv
  ./run.sh dev                        启动本地开发 API
  ./run.sh db-create                  创建 DATABASE_NAME（不会清理已有数据）
  ./run.sh init                       应用迁移并导入角色、菜单和 Casbin 初始数据
  ./run.sh seed [--env=dev]           幂等导入缺失的初始角色、菜单和 Casbin 策略
  ./run.sh revision "说明"            生成 Alembic 迁移
  ./run.sh check-resources            只读检查权限资源及预计撤权
  ./run.sh sync-resources             按当前路由同步 API 权限资源
  ./run.sh rename-tables --to tpl_ [--apply]  预览或执行表前缀切换
  ./run.sh upgrade                    应用 Alembic 迁移
  ./run.sh reset                      清空开发库表、重建 Schema 并重新导入初始数据
  ./run.sh admin-create --username admin
  ./run.sh help                       显示帮助

MySQL 和 Redis 由本机服务管理方式启动；本脚本不会启动、停止或重置它们。
reset 只允许 ENVIRONMENT=dev，并要求交互输入 RESET；该操作会删除开发库中的数据。
EOF
}

case "${1:-help}" in
  compile) compile_deps ;;
  sync) sync_deps ;;
  dev) start_dev ;;
  db-create) create_database ;;
  init) init ;;
  seed) seed "$@" ;;
  revision) revision "$@" ;;
  rename-tables) shift; prepare_app; run_module scripts.rename_tables "$@" ;;
  upgrade) upgrade ;;
  check-resources) shift; ensure_python; run_module scripts.sync_resources --check-only "$@" ;;
  sync-resources) shift; ensure_python; run_module scripts.sync_resources "$@" ;;
  reset) reset "$@" ;;
  admin-create) create_admin "$@" ;;
  help|-h|--help) usage ;;
  *)
    usage >&2
    die "未知命令：$1"
    ;;
esac
