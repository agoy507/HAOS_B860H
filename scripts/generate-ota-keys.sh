#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
KEY_DIR="${REPO_ROOT}/.ota-keys"

mkdir -p "${KEY_DIR}" "${REPO_ROOT}/ota"
if [[ -f "${KEY_DIR}/key.pem" ]]; then
  echo "Keypair already exists in ${KEY_DIR}. Remove it manually if you want to rotate keys."
  exit 1
fi

openssl req -x509 -newkey rsa:4096 -keyout "${KEY_DIR}/key.pem" \
  -out "${KEY_DIR}/cert.pem" -days 3650 -nodes \
  -subj "/O=HassOS/CN=HassOS ZTE B860H OTA Signing Certificate"
chmod 600 "${KEY_DIR}/key.pem"
cp "${KEY_DIR}/cert.pem" "${REPO_ROOT}/ota/ota-cert.pem"

echo "Generated persistent OTA keypair:"
echo "  Private key (KEEP SECRET, gitignored): ${KEY_DIR}/key.pem"
echo "  Public cert (safe to commit):          ${REPO_ROOT}/ota/ota-cert.pem"
openssl x509 -in "${REPO_ROOT}/ota/ota-cert.pem" -noout -subject -fingerprint -sha256
