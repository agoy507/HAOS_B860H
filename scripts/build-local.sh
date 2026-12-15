#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TARGET_DIR="${1:-${REPO_ROOT}/operating-system}"
HAOS_REF="${2:-18.5}"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is not installed. HAOS Buildroot requires Linux + Docker." >&2
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "ERROR: docker daemon is not running or current user lacks permission." >&2
  exit 1
fi

AVAIL_KB="$(df -Pk "${REPO_ROOT}" | awk 'NR==2 {print $4}')"
AVAIL_GB="$((AVAIL_KB / 1024 / 1024))"
if (( AVAIL_GB < 45 )); then
  echo "WARNING: Only ${AVAIL_GB} GB free in ${REPO_ROOT}. Full HAOS Buildroot compile typically needs >= 45-60 GB." >&2
fi

python3 "${SCRIPT_DIR}/verify_overlay.py"
bash "${SCRIPT_DIR}/apply-overlay.sh" "${TARGET_DIR}" "${HAOS_REF}"

echo "Starting HAOS build for target zte_b860h..."
cd "${TARGET_DIR}"
./scripts/enter.sh make zte_b860h

echo "Build complete. Generated images:"
ls -lh "${TARGET_DIR}/output/images/haos_zte-b860h-"*
