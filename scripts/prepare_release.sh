#!/usr/bin/env bash
# Validate a candidate or archive a clean commit. No Git writes or publication.
set -euo pipefail
cd "$(dirname "$0")/.."
case ${1:---check} in
    --check|--package) ;;
    *) echo 'Usage: scripts/prepare_release.sh [--check|--package]' >&2; exit 2 ;;
esac
git diff --check HEAD
bash -n deploy/manage.sh
docker compose --env-file deploy/.env.example -f compose.yaml config -q
bash scripts/check_stages.sh static
version=$(<VERSION)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+([+-][a-zA-Z0-9.-]+)?$ ]]
grep -Fq "## $version" CHANGELOG.md
if [[ ${1:-} != --package ]]; then
    echo '预检通过，未生成发布包。打包前请完成安装、升级及恢复验收。'
    exit
fi
if [[ -n $(git status --porcelain --untracked-files=all) ]]; then
    echo '存在未提交的变更，拒绝打包。' >&2
    exit 1
fi
commit=$(git rev-parse HEAD)
if git ls-tree -r --name-only "$commit" | grep -Ev '(\.example|^backend/wheels/\.gitignore)$' | grep -E '(^|/)\.env($|\.)|^backend/(static/upload|var|wheels)/|^deploy/backups/|\.(key|pem)$'; then
    echo '请移除被跟踪的敏感文件或运行数据。' >&2
    exit 1
fi
name="fastapi-tpl-$version"
mkdir -p release
dest="release/$name"
mkdir "$dest"
git archive --format=tar --prefix="$name/" "$commit" | gzip -n > "$dest/$name.tar.gz"
printf '%s\n' "$commit" > "$dest/COMMIT"
(cd "$dest"; sha256sum "$name.tar.gz" COMMIT > SHA256SUMS; sha256sum -c SHA256SUMS)
