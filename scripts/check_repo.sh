#!/usr/bin/env bash
set -euo pipefail

# One-command Geneon Design Guide violation checker for any local repo.
# Usage:
#   ../geneon-design/scripts/check_repo.sh <target-repo-dir> [--json]
#   ../geneon-design/scripts/check_repo.sh --demo

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESIGN_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SPEC_DIR="$DESIGN_ROOT/specs/design-spec-lean"
BIN="$SPEC_DIR/.lake/build/bin/check-geneon"

export PATH="$HOME/.elan/bin:$PATH"

if [ ! -x "$BIN" ]; then
  if ! command -v lake >/dev/null 2>&1; then
    echo "Error: Lean 4 (lake) が見つかりません。elan を入れてから再実行してください。" >&2
    exit 2
  fi
  echo "[geneon-design] Building Lean 4 verifier (check-geneon)..." >&2
  (cd "$SPEC_DIR" && lake build)
fi

if [ "${1:-}" = "--demo" ]; then
  shift
  exec "$BIN" --demo "$@"
fi

TARGET="${1:-.}"
shift || true
exec "$BIN" --repo "$TARGET" "$@"
