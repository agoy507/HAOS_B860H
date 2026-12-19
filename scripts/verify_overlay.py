#!/usr/bin/env python3
"""Static validator for the ZTE B860H Home Assistant OS 18.5 overlay."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    ".github/workflows/build-haos-b860h.yml",
    "README.md",
    "ota/ota-cert.pem",
    "scripts/apply-overlay.sh",
    "scripts/build-local.sh",
    "scripts/generate-ota-keys.sh",
    "scripts/verify_overlay.py",
    "buildroot-external/configs/zte_b860h_defconfig",
    "buildroot-external/package/zte-rtl8189fs/Config.in",
    "buildroot-external/package/zte-rtl8189fs/zte-rtl8189fs.mk",
    "buildroot-external/board/zte/b860h/meta",
    "buildroot-external/board/zte/b860h/aml_autoscript.cmd",
    "buildroot-external/board/zte/b860h/s905_autoscript.cmd",
    "buildroot-external/board/zte/b860h/uboot-boot.ush",
    "buildroot-external/board/zte/b860h/haos-hook.sh",
    "buildroot-external/board/zte/b860h/uboot.config",
    "buildroot-external/board/zte/b860h/kernel.config",
    "buildroot-external/board/zte/b860h/boot-env.txt",
    "buildroot-external/board/zte/b860h/cmdline.txt",
    "buildroot-external/board/zte/b860h/haos-ota.txt",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/modprobe.d/8189fs.conf",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/modprobe.d/r8723bs.conf",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/sbin/haos-ota-update",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system/haos-ota-update.service",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system/haos-ota-update.timer",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system/systemd-time-wait-sync.service.d/timeout.conf",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system/haos-supervisor.service.d/90-b860h-timesync.conf",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system/haos-timesync-supervisor-sync.path",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system/haos-timesync-supervisor-sync.service",
    "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system-preset/80-haos-ota.preset",
    "buildroot-external/board/zte/b860h/patches/linux/0001-arm64-dts-amlogic-add-zte-b860h.patch",
]


def check_files_and_lf(errors):
    for rel in REQUIRED_FILES:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"Missing required file: {rel}")

    # /etc/modprobe.d is bind-mounted over by etc-modprobe.d.mount in HAOS
    shadowed = ROOT / "buildroot-external/board/zte/b860h/rootfs-overlay/etc/modprobe.d"
    if shadowed.exists():
        errors.append("rootfs-overlay/etc/modprobe.d is shadowed at runtime; use usr/lib/modprobe.d instead")

    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or ".git" in p.parts or ".ota-keys" in p.parts:
            continue
        raw = p.read_bytes()
        if b"\r" in raw:
            errors.append(f"CR/CRLF line ending found in {p.relative_to(ROOT)}")


def parse_kv(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"')
    return out


def check_defconfig(errors):
    dc_path = ROOT / "buildroot-external/configs/zte_b860h_defconfig"
    text = dc_path.read_text(encoding="utf-8")
    kv = parse_kv(dc_path)

    for forbidden in ("odroid-c2", "odroid_c2", "OdroidC2", "HARDKERNEL_BOOT", "RPI_RF_MOD", "BR2_PACKAGE_RTL8189FS="):
        if forbidden in text:
            errors.append(f"Forbidden leftover reference '{forbidden}' in zte_b860h_defconfig")

    expected_kv = {
        "BR2_LINUX_KERNEL_CUSTOM_VERSION_VALUE": "6.18.58",
        "BR2_LINUX_KERNEL_INTREE_DTS_NAME": "amlogic/meson-gxl-s905x-b860h",
        "BR2_TARGET_UBOOT_CUSTOM_VERSION_VALUE": "2026.04",
        "BR2_TARGET_UBOOT_BOARD_DEFCONFIG": "p212",
        "BR2_PACKAGE_ZTE_RTL8189FS": "y",
        "BR2_PACKAGE_BLUETOOTH_RTL8723": "y",
        "BR2_PACKAGE_BLUEZ5_UTILS": "y",
        "BR2_PACKAGE_RAUC": "y",
        "BR2_PACKAGE_RAUC_NETWORK": "y",
        "BR2_PACKAGE_JQ": "y",
        "BR2_PACKAGE_LIBCURL_CURL": "y",
        "BR2_PACKAGE_RTL8821CU": "y",
        "BR2_PACKAGE_RTL88X2BU": "y",
        "BR2_PACKAGE_HASSIO_ARCH": "aarch64",
        "BR2_PACKAGE_HASSIO_MACHINE": "qemuarm-64",
        "BR2_PACKAGE_OS_AGENT_BOARD": "GenericAarch64",
    }
    for k, expected in expected_kv.items():
        if kv.get(k) != expected:
            errors.append(f"zte_b860h_defconfig {k}={kv.get(k)!r}, expected {expected!r}")

    for ref in re.findall(r"\$\(BR2_EXTERNAL_HAOS_PATH\)/(board/zte/[^\s\"']+)", text):
        if not (ROOT / "buildroot-external" / ref).exists():
            errors.append(f"Referenced path missing in overlay: buildroot-external/{ref}")


def check_meta_and_boot(errors):
    meta = parse_kv(ROOT / "buildroot-external/board/zte/b860h/meta")
    expected_meta = {
        "BOARD_ID": "zte-b860h",
        "BOOTLOADER": "uboot",
        "KERNEL_FILE": "Image",
        "PARTITION_TABLE_TYPE": "mbr",
        "BOOT_SPL": "false",
        "BOOT_ENV_SIZE": "0x2000",
        "SUPERVISOR_MACHINE": "qemuarm-64",
        "SUPERVISOR_ARCH": "aarch64",
    }
    for k, v in expected_meta.items():
        if meta.get(k) != v:
            errors.append(f"meta {k}={meta.get(k)!r}, expected {v!r}")

    s905 = (ROOT / "buildroot-external/board/zte/b860h/s905_autoscript.cmd").read_text(encoding="utf-8")
    if "0x1000000 u-boot.ext" not in s905:
        errors.append("s905_autoscript.cmd must load u-boot.ext to 0x1000000")

    ush = (ROOT / "buildroot-external/board/zte/b860h/uboot-boot.ush").read_text(encoding="utf-8")
    for required in (
        "part start ${devtype} ${devnum} 9 dev_env",
        "${devtype} read ${ramdisk_addr_r} ${dev_env} 0x10",
        "env import -c ${ramdisk_addr_r} 0x2000",
        "PARTUUID=48617373-06",
        "PARTUUID=48617373-08",
        "rootfstype=erofs",
        'setenv fdtfile "meson-gxl-s905x-b860h.dtb"',
        "load ${devtype} ${devnum}:5 ${kernel_addr_r} Image",
        "load ${devtype} ${devnum}:7 ${kernel_addr_r} Image",
        "booti ${kernel_addr_r} - ${fdt_addr_r}",
    ):
        if required not in ush:
            errors.append(f"uboot-boot.ush missing required expression: {required}")
    if re.search(r"\bmmc\s+\$\{devnum\}", ush):
        errors.append("uboot-boot.ush still hardcodes 'mmc ${devnum}' instead of '${devtype} ${devnum}'")


def check_ota_and_workflow(errors):
    cert = (ROOT / "ota/ota-cert.pem").read_text(encoding="utf-8")
    if "-----BEGIN CERTIFICATE-----" not in cert or "-----END CERTIFICATE-----" not in cert:
        errors.append("ota/ota-cert.pem is not a valid PEM certificate")
    if "PRIVATE KEY" in cert:
        errors.append("ota/ota-cert.pem must NEVER contain a private key")

    ota_txt = parse_kv(ROOT / "buildroot-external/board/zte/b860h/haos-ota.txt")
    if not ota_txt.get("OTA_MANIFEST_URL", "").startswith("https://github.com/agoy507/HAOS_B860H/releases/latest/download/"):
        errors.append("haos-ota.txt must lock OTA_MANIFEST_URL to GitHub releases/latest/download/")

    hook = (ROOT / "buildroot-external/board/zte/b860h/haos-hook.sh").read_text(encoding="utf-8")
    if "haos-ota.txt" not in hook:
        errors.append("haos-hook.sh must copy haos-ota.txt into BOOT_DATA")

    updater = (ROOT / "buildroot-external/board/zte/b860h/rootfs-overlay/usr/sbin/haos-ota-update").read_text(encoding="utf-8")
    if "/mnt/data/.ota-tmp" not in updater:
        errors.append("haos-ota-update must download bundles to /mnt/data/.ota-tmp (not 16MB zram /tmp)")
    if "/tmp/" in updater:
        errors.append("haos-ota-update must not use /tmp/ for large downloads")

    preset = (ROOT / "buildroot-external/board/zte/b860h/rootfs-overlay/usr/lib/systemd/system-preset/80-haos-ota.preset").read_text(encoding="utf-8")
    if "enable haos-ota-update.timer" not in preset:
        errors.append("80-haos-ota.preset must enable haos-ota-update.timer")
    if "enable haos-timesync-supervisor-sync.path" not in preset:
        errors.append("80-haos-ota.preset must enable haos-timesync-supervisor-sync.path")

    wf = (ROOT / ".github/workflows/build-haos-b860h.yml").read_text(encoding="utf-8")
    for marker in (
        "secrets.RAUC_KEY_PEM",
        "secrets.RAUC_CERT_PEM",
        "ota/ota-cert.pem",
        "haos_zte-b860h-latest.raucb",
        "latest.json",
        "schedule:",
    ):
        if marker not in wf:
            errors.append(f"Workflow missing OTA server/key marker: {marker}")

    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    if ".ota-keys/" not in gi:
        errors.append(".gitignore must ignore .ota-keys/")


def check_wifi_bt_and_patch(errors):
    kcfg = parse_kv(ROOT / "buildroot-external/board/zte/b860h/kernel.config")
    for sym in (
        "CONFIG_DWMAC_MESON",
        "CONFIG_MDIO_BUS_MUX_MESON_GXL",
        "CONFIG_PHY_MESON_GXL_USB2",
        "CONFIG_BRCMFMAC_SDIO",
        "CONFIG_RTL8723BS",
        "CONFIG_BT_HCIUART_H4",
        "CONFIG_BT_HCIUART_3WIRE",
        "CONFIG_BT_HCIUART_BCM",
        "CONFIG_BT_HCIUART_RTL",
        "CONFIG_SERIAL_DEV_CTRL_TTYPORT",
    ):
        if sym not in kcfg:
            errors.append(f"kernel.config missing required option: {sym}")

    mk = (ROOT / "buildroot-external/package/zte-rtl8189fs/zte-rtl8189fs.mk").read_text(encoding="utf-8")
    if "CONFIG_PLATFORM_AML_S905=y" in mk:
        errors.append("zte-rtl8189fs.mk must not enable CONFIG_PLATFORM_AML_S905=y")
    if "ZTE_RTL8189FS_LICENSE_FILES" in mk:
        errors.append("zte-rtl8189fs.mk must not set ZTE_RTL8189FS_LICENSE_FILES (repo has no LICENSE file)")

    patch_text = (
        ROOT / "buildroot-external/board/zte/b860h/patches/linux/0001-arm64-dts-amlogic-add-zte-b860h.patch"
    ).read_text(encoding="utf-8")
    if "/dts-v1/;" in patch_text:
        errors.append("DTS patch must not contain duplicate /dts-v1/; when including meson-gxl-s905x-p212.dts")
    if "GPIODV_27" not in patch_text or "&sdio_pwrseq" not in patch_text:
        errors.append("DTS patch must override &sdio_pwrseq reset-gpios with GPIODV_27")
    if "+dtb-$(CONFIG_ARCH_MESON) += meson-gxl-s905x-b860h.dtb" not in patch_text:
        errors.append("DTS patch missing Makefile dtb entry for meson-gxl-s905x-b860h.dtb")

    lines = patch_text.splitlines()
    idx = 0
    while idx < len(lines):
        m = re.match(r"^@@ -(\d+),(\d+) \+(\d+),(\d+) @@", lines[idx])
        if m:
            old_n, new_n = int(m.group(2)), int(m.group(4))
            idx += 1
            seen_old = seen_new = 0
            while idx < len(lines) and not lines[idx].startswith(("@@ ", "--- ", "diff ")):
                c = lines[idx][:1]
                if c == " ":
                    seen_old += 1
                    seen_new += 1
                elif c == "-":
                    seen_old += 1
                elif c == "+":
                    seen_new += 1
                idx += 1
            if seen_old != old_n or seen_new != new_n:
                errors.append(f"Invalid hunk count at {m.group(0)}: got -{seen_old} +{seen_new}")
            continue
        idx += 1


def main():
    errors = []
    check_files_and_lf(errors)
    if not errors:
        check_defconfig(errors)
        check_meta_and_boot(errors)
        check_ota_and_workflow(errors)
        check_wifi_bt_and_patch(errors)

    if errors:
        print("OVERLAY VERIFICATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"ALL CHECKS PASSED ({len(REQUIRED_FILES)} files verified, strict LF, config, OTA & patch valid).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
