# Home Assistant OS 18.5 untuk ZTE ZXV10 B860H (`zte-b860h`)

Board overlay Buildroot untuk membangun **Home Assistant OS (HAOS) 18.5** (`aarch64`, Linux `6.18.58`, U-Boot `2026.04`) agar bisa boot di STB **ZTE ZXV10 B860H** (Amlogic S905X / `meson-gxl`), lengkap dengan dukungan update OTA `.raucb` (slot A/B).

## Arsitektur Boot di ZTE B860H

Image ini memakai partisi **MBR** (`BOOT_SPL=false`) agar aman di-boot dari **SD Card atau USB** tanpa menimpa U-Boot vendor Amlogic di eMMC internal STB:

1. **Vendor Amlogic U-Boot (di eMMC STB)** menjalankan `aml_autoscript` → `s905_autoscript` dari SD Card (`mmc 0`) atau USB (`usb 0..3`).
2. `s905_autoscript` memuat **`u-boot.ext`** (mainline U-Boot `2026.04` target `p212` di alamat `0x1000000`) lalu menjalankannya.
3. Mainline U-Boot menjalankan `boot.scr` (`uboot-boot.ush`), membaca state slot RAUC di partisi 9 (`hassos-bootstate`), memuat DTB `meson-gxl-s905x-b860h.dtb` dan kernel `Image` dari `hassos-kernel0`/`hassos-kernel1` (SquashFS), lalu boot ke rootfs `EROFS` (`hassos-system0`/`hassos-system1`).

## Dukungan Driver WiFi, Bluetooth, & Hardware B860H

Berdasarkan inspeksi langsung log hardware Armbian di `ArmbianPrintServer Bookworm clean.img`:
- **Ethernet**: Amlogic S905X internal RMII (`CONFIG_DWMAC_MESON=y`, `CONFIG_MDIO_BUS_MUX_MESON_GXL=y`) aktif langsung di `eth0`.
- **WiFi Onboard & USB**:
  - STB B860H pada image Armbian terdeteksi memakai chip SDIO **Realtek RTL8189FS / RTL8189FTV** (`8189fs.ko`, signature `0x88f1`) dengan pin reset SDIO `GPIODV_27` (`&sdio_pwrseq` sudah disesuaikan di DTS patch).
  - Karena `rtl8189fs` tidak ada di mainline Linux 6.18, paket Buildroot out-of-tree `zte-rtl8189fs` (`jwrdegoede/rtl8189ES_linux` commit `13bbdbc7`) sudah ditambahkan bersama `usr/lib/modprobe.d/8189fs.conf` (`rtw_power_mgnt=0 rtw_enusbss=0`).
  - Varian B860H lain dan dongle WiFi USB juga tercakup: `brcmfmac` + `CONFIG_BRCMFMAC_SDIO=y` (AP6212/AP6330), `r8723bs` (`CONFIG_RTL8723BS=m` + `usr/lib/modprobe.d/r8723bs.conf`), `rtl8xxxu`, `rtw88`, `rtw89`, `rtl8821cu`, `rtl88x2bu`, serta firmware `linux-firmware`.
- **Bluetooth**:
  - Di varian B860H yang memakai chip RTL8189FTV, modul tersebut umumnya WiFi-only (pada log Armbian `hci_uart_bcm` mengalami timeout `0xfc18` karena tidak ada chip BT Broadcom di UART).
  - Seluruh stack Bluetooth tetap diaktifkan (`BR2_PACKAGE_BLUEZ5_UTILS=y`, `BR2_PACKAGE_BLUETOOTH_RTL8723=y`, `CONFIG_BT_HCIBTUSB*`, `CONFIG_BT_HCIBTSDIO`, `CONFIG_BT_HCIUART_BCM`/`RTL`/`H4`/`3WIRE`, serta firmware BT) agar **dongle USB Bluetooth** maupun varian B860H dengan chip combo Broadcom/RTL8723BS langsung berfungsi.

## Setup Kunci OTA Permanen (`.raucb`) di GitHub Actions

Agar file `.raucb` dari build-build berikutnya selalu cocok dan dipercaya oleh HAOS yang sudah terpasang di microSD STB:

1. **Tambahkan GitHub Secret**:
   - Buka repo GitHub → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
   - Buat secret bernama **`RAUC_KEY_PEM`**, lalu isi dengan isi lengkap file `.ota-keys/key.pem` (file privat yang digenerate lokal dan di-ignore oleh Git — **jangan pernah commit `key.pem` ke repo**).
   - Sertifikat publik pasangannya sudah tersimpan di `ota/ota-cert.pem` (atau bisa juga diisi ke secret **`RAUC_CERT_PEM`** jika memakai pasangan kunci lain).
2. **Build ulang & flash sekali image dasar (`.img.xz`)** yang memakai kunci permanen tersebut ke microSD. Mulai saat itu, `/etc/rauc/keyring.pem` di STB sudah mempercayai kunci permanen Anda.

## Cara Build

### Opsi A — GitHub Actions (Disarankan)
1. Pastikan secret `RAUC_KEY_PEM` sudah diisi.
2. Buka tab **Actions** → pilih **Build HAOS for ZTE B860H** → klik **Run workflow**:
   - `haos_ref`: versi upstream HAOS (default `18.5`).
   - `version_suffix`: isi misalnya `1` untuk menghasilkan versi `18.5.1` saat membuat build update OTA.
   - `publish_release`: centang `true` jika ingin otomatis upload `.img.xz` & `.raucb` ke **GitHub Releases** supaya punya link HTTPS langsung.

### Opsi B — Build Lokal di Linux / WSL2 + Docker
Full build HAOS membutuhkan **Linux + Docker + ~45–60 GB disk kosong**:
```bash
chmod +x scripts/apply-overlay.sh scripts/build-local.sh scripts/verify_overlay.py
./scripts/build-local.sh
```

## Cara Flash Awal & Update OTA di STB ZTE B860H

1. **Instalasi Pertama**: Flash `haos_zte-b860h-18.5.img.xz` ke **microSD (>= 16 GB Class 10/A1)** atau **USB flash drive** menggunakan Rufus, BalenaEtcher, atau Raspberry Pi Imager. **Jangan flash ke eMMC internal.**
2. **Update OTA Selanjutnya (`.raucb`) tanpa format microSD**:
   Masuk ke shell host HAOS (konsol `ha >` → `login`, atau SSH host port `22222`), lalu jalankan:
   ```bash
   haos-ota-update status
   haos-ota-update https://github.com/agoy507/HAOS_B860H/releases/download/v18.5.1/haos_zte-b860h-18.5.1.raucb
   reboot
   ```
   (Bisa juga pakai path file lokal, misalnya `haos-ota-update /tmp/update.raucb`.)
