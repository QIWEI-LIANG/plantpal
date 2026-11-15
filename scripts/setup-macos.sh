#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

if [[ "$(uname -s)" != Darwin ]]; then
  echo '此安装脚本用于 macOS；Windows 手动安装步骤见 README。' >&2
  exit 1
fi
for tool in node pnpm python3; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "缺少 $tool，请先按 README 安装。" >&2
    exit 1
  fi
done
node -e '
const [major, minor] = process.versions.node.split(".").map(Number)
if (!((major === 20 && minor >= 19) || (major === 22 && minor >= 13) || major >= 24)) {
  console.error("Node 版本不满足 package.json 要求，请安装 Node 24 或更新的兼容版本。")
  process.exit(1)
}
'

# Keep downloaded runtimes and caches inside the ignored project directory.
export PIP_CACHE_DIR="$project_root/.tools/pip-cache"
export UV_CACHE_DIR="$project_root/.tools/uv-cache"
export UV_PYTHON_INSTALL_DIR="$project_root/.tools/python"
uv_bin="$project_root/.tools/uv/bin/uv"
if [[ ! -x "$uv_bin" ]]; then
  python3 -m venv .tools/uv
  .tools/uv/bin/python -m pip install --disable-pip-version-check uv==0.13.8
fi

if [[ -e backend/.venv || -L backend/.venv ]]; then
  if [[ ! -x backend/.venv/bin/python ]] || ! backend/.venv/bin/python -c 'import sys; sys.exit(sys.version_info[:2] != (3, 11))'; then
    echo 'backend/.venv 不适用于当前项目。请先将其重命名备份，再重新执行；保留 .env、数据库和 media。' >&2
    exit 1
  fi
else
  "$uv_bin" python install 3.11 --no-bin
  "$uv_bin" venv --managed-python --python 3.11 --seed backend/.venv
fi

backend/.venv/bin/python -m pip install --disable-pip-version-check -r backend/requirements-lock.txt
pnpm install --frozen-lockfile --store-dir "$project_root/.tools/pnpm-store"
pnpm --dir plant-nursery install --frozen-lockfile --store-dir "$project_root/.tools/pnpm-store"
pnpm init:backend
echo '安装完成。两个终端分别运行 pnpm dev:backend 和 pnpm dev，打开 http://127.0.0.1:5173/'
