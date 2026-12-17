#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TARGET_DIR="${1:-${REPO_ROOT}/operating-system}"
HAOS_REF="${2:-18.5}"

if [[ ! -d "${TARGET_DIR}/.git" ]]; then
  echo "Cloning home-assistant/operating-system (ref: ${HAOS_REF}) into ${TARGET_DIR}..."
  git clone --depth 1 --branch "${HAOS_REF}" https://github.com/home-assistant/operating-system.git "${TARGET_DIR}"
fi

if [[ ! -f "${TARGET_DIR}/buildroot/Makefile" ]]; then
  echo "Initializing buildroot submodule..."
  git -C "${TARGET_DIR}" submodule update --init --depth 1
fi

echo "Applying ZTE B860H board overlay into ${TARGET_DIR}..."
rm -rf "${TARGET_DIR}/buildroot-external/board/zte" \
       "${TARGET_DIR}/buildroot-external/package/zte-rtl8189fs"
mkdir -p "${TARGET_DIR}/buildroot-external/board/zte" \
         "${TARGET_DIR}/buildroot-external/package/zte-rtl8189fs"

cp -a "${REPO_ROOT}/buildroot-external/board/zte/." "${TARGET_DIR}/buildroot-external/board/zte/"
cp -a "${REPO_ROOT}/buildroot-external/package/zte-rtl8189fs/." "${TARGET_DIR}/buildroot-external/package/zte-rtl8189fs/"
cp -a "${REPO_ROOT}/buildroot-external/configs/zte_b860h_defconfig" "${TARGET_DIR}/buildroot-external/configs/zte_b860h_defconfig"

CONFIG_IN="${TARGET_DIR}/buildroot-external/Config.in"
RTL8189FS_SOURCE='source "$BR2_EXTERNAL_HAOS_PATH/package/zte-rtl8189fs/Config.in"'
if ! grep -Fqx "${RTL8189FS_SOURCE}" "${CONFIG_IN}"; then
  printf '%s\n' "${RTL8189FS_SOURCE}" >> "${CONFIG_IN}"
fi

chmod +x "${TARGET_DIR}/buildroot-external/board/zte/b860h/haos-hook.sh"
chmod +x "${TARGET_DIR}/buildroot-external/board/zte/b860h/rootfs-overlay/usr/sbin/haos-ota-update"

# Copy persistent local OTA signing keys if present (for local builds)
if [[ -f "${REPO_ROOT}/.ota-keys/key.pem" ]]; then
  cp "${REPO_ROOT}/.ota-keys/key.pem" "${TARGET_DIR}/key.pem"
  chmod 600 "${TARGET_DIR}/key.pem"
  if [[ -f "${REPO_ROOT}/.ota-keys/cert.pem" ]]; then
    cp "${REPO_ROOT}/.ota-keys/cert.pem" "${TARGET_DIR}/cert.pem"
  elif [[ -f "${REPO_ROOT}/ota/ota-cert.pem" ]]; then
    cp "${REPO_ROOT}/ota/ota-cert.pem" "${TARGET_DIR}/cert.pem"
  fi
fi

echo "Overlay applied successfully."
