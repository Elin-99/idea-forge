#!/usr/bin/env bash
# 一键发布到 GitHub
#
# 用法：
#   ./scripts/publish.sh                    # 交互式，提示输入仓库名
#   ./scripts/publish.sh my-idea-forge      # 指定仓库名
#   ./scripts/publish.sh my-idea-forge https://github.com/you  # 指定 owner
#
# 前置条件（二选一）：
#   A. 已安装 gh CLI 并登录：gh auth login
#   B. 设置环境变量 GITHUB_TOKEN（需 repo 权限）

set -euo pipefail

REPO_NAME="${1:-}"
OWNER="${2:-}"

cd "$(dirname "$0")/.."

if [ -z "$REPO_NAME" ]; then
  echo "仓库名（例如 idea-forge）："
  read -r REPO_NAME
fi

if [ -z "$OWNER" ]; then
  # 尝试从 gh 读取当前用户
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    OWNER="$(gh api user --jq .login 2>/dev/null || echo "")"
  fi
  if [ -z "$OWNER" ]; then
    echo "GitHub 用户名/组织名："
    read -r OWNER
  fi
fi

SLUG="${OWNER}/${REPO_NAME}"
echo "→ 目标仓库：https://github.com/${SLUG}"

# 1. 提交本地改动
if [ -n "$(git status --porcelain)" ]; then
  echo "→ 提交本地改动"
  git add -A
  git commit -m "$(git log -1 --pretty=%B | head -1)"
fi

# 2. 创建远端
REMOTE_EXISTS=0
if git remote get-url origin >/dev/null 2>&1; then
  REMOTE_EXISTS=1
  git remote set-url origin "https://github.com/${SLUG}.git"
  echo "→ 更新已有远端"
else
  git remote add origin "https://github.com/${SLUG}.git"
  echo "→ 添加远端"
fi

if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  echo "→ 用 gh 创建仓库"
  if gh repo view "$SLUG" >/dev/null 2>&1; then
    echo "  仓库已存在，跳过创建"
  else
    gh repo create "$SLUG" \
      --public \
      --description "把模糊想法收敛成能用的东西 + AI 可直接照做的执行清单" \
      --source=. \
      --remote=origin \
      --push
    echo "✓ 已创建并推送"
    exit 0
  fi
elif [ -z "${GITHUB_TOKEN:-}" ]; then
  echo ""
  echo "✗ 无法自动创建仓库：未检测到 gh CLI 登录态，也没有 GITHUB_TOKEN。"
  echo ""
  echo "  方案 A（推荐）：安装并登录 gh"
  echo "    winget install GitHub.cli && gh auth login && gh auth setup-git"
  echo ""
  echo "  方案 B：手动创建"
  echo "    1. 打开 https://github.com/new ，仓库名填 ${REPO_NAME}，选 Public"
  echo "    2. 不要勾选 README/.gitignore/LICENSE（本地已有）"
  echo "    3. 回到这里执行："
  echo "       git push -u origin main"
  echo ""
  echo "  方案 C：用 Token"
  echo "    设置 GITHUB_TOKEN 后重跑本脚本"
  exit 1
fi

echo "→ 推送"
git push -u origin main

echo ""
echo "✓ 发布完成：https://github.com/${SLUG}"
echo ""
echo "接下来建议："
echo "  1. 在仓库 Settings → Topics 添加：agent-skills, claude, prompt-engineering, brainstorming"
echo "  2. 在仓库 About 里填上简介"
echo "  3. 打个 release tag：git tag -a v1.0.0 -m 'v1.0.0' && git push origin v1.0.0"
