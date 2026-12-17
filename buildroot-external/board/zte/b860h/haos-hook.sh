#!/bin/bash
# shellcheck disable=SC2155

function haos_pre_image() {
    local BOOT_DATA="$(path_boot_dir)"

    # Amlogic vendor U-Boot chainload scripts (SD & USB) + mainline U-Boot binary
    "${HOST_DIR}/bin/mkimage" -C none -A arm -T script -d "${BOARD_DIR}/aml_autoscript.cmd" "${BOOT_DATA}/aml_autoscript"
    "${HOST_DIR}/bin/mkimage" -C none -A arm -T script -d "${BOARD_DIR}/s905_autoscript.cmd" "${BOOT_DATA}/s905_autoscript"
    cp "${BINARIES_DIR}/u-boot.bin" "${BOOT_DATA}/u-boot.ext"

    # HAOS boot script, B860H DTB, and optional overlays/config
    cp "${BINARIES_DIR}/boot.scr" "${BOOT_DATA}/boot.scr"
    cp "${BINARIES_DIR}/meson-gxl-s905x-b860h.dtb" "${BOOT_DATA}/meson-gxl-s905x-b860h.dtb"

    mkdir -p "${BOOT_DATA}/overlays"
    if compgen -G "${BINARIES_DIR}/*.dtbo" > /dev/null; then
        cp "${BINARIES_DIR}"/*.dtbo "${BOOT_DATA}/overlays/"
    fi
    cp "${BOARD_DIR}/boot-env.txt" "${BOOT_DATA}/haos-config.txt"
    cp "${BOARD_DIR}/cmdline.txt" "${BOOT_DATA}/cmdline.txt"
    cp "${BOARD_DIR}/haos-ota.txt" "${BOOT_DATA}/haos-ota.txt"
}

function haos_post_image() {
    convert_disk_image_xz
}
