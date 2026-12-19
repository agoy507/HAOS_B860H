# Home Assistant OS 18.5 untuk ZTE ZXV10 B860H (`zte-b860h`)

Board overlay Buildroot untuk membangun **Home Assistant OS (HAOS) 18.5** (`aarch64`, Linux `6.18.58`, U-Boot `2026.04`) agar bisa boot di STB **ZTE ZXV10 B860H** (Amlogic S905X / `meson-gxl`), lengkap dengan **server update OTA otomatis di GitHub Releases** dan **auto-updater di STB**.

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
- **RTC & Sinkronisasi Waktu Boot Awal**:
  - STB ZTE B860H tidak memiliki baterai RTC, sehingga boot pertama dari image baru dimulai dari tanggal build. Overlay ini memperpanjang batas tunggu `systemd-time-wait-sync` ke `90s` dan menyertakan `haos-timesync-supervisor-sync.path`/`.service` untuk me-restart `haos-supervisor.service` sekali bila NTP baru sinkron setelah Supervisor terlanjur menyala, mencegah deadlock SSL/DNS saat onboarding.

## Server Update OTA Otomatis (GitHub Releases + STB Timer)

### 1. Sisi GitHub (Server Build & Release Otomatis)
Workflow `.github/workflows/build-haos-b860h.yml`:
- Berjalan saat **push ke `main`**, **manual (`workflow_dispatch`)**, dan **terjadwal otomatis setiap minggu** (Minggu 19:00 UTC / Senin 02:00 WIB) untuk mengecek rilis baru di `home-assistant/operating-system`.
- Jika ada versi HAOS baru (atau ada pembaruan overlay pada push ke `main`), workflow otomatis build, menandatangani `.raucb` dengan `RAUC_KEY_PEM` (kunci privat di GitHub Secrets + sertifikat publik di `ota/ota-cert.pem`), dan mem-publish ke **GitHub Releases** dengan URL terkunci:
  - Manifest: `https://github.com/agoy507/HAOS_B860H/releases/latest/download/latest.json`
  - Bundle OTA: `https://github.com/agoy507/HAOS_B860H/releases/latest/download/haos_zte-b860h-latest.raucb`

### 2. Sisi Perangkat ZTE B860H (Auto-Updater)
- Unit `haos-ota-update.timer` aktif otomatis di STB dan mengecek `latest.json` setiap hari pukul `03:30` (dengan pengaman verifikasi SHA-256 + tanda tangan kriptografi `ota-cert.pem` via RAUC, serta fallback otomatis ke slot lama bila boot baru gagal).
- Konfigurasi ada di `/mnt/boot/haos-ota.txt` (partisi FAT32 `hassos-boot`, otomatis dipertahankan saat OTA):
  - `OTA_ENABLED=true` (ubah ke `false` untuk mematikan auto-update)
  - `OTA_MANIFEST_URL=https://github.com/agoy507/HAOS_B860H/releases/latest/download/latest.json`
  - `OTA_AUTO_REBOOT=true` (ubah ke `false` jika ingin update terpasang diam-diam ke slot cadangan dan menunggu reboot manual)
- Perintah manual di shell STB (`ha >` → `login`, atau SSH host port `22222`):
  ```bash
  haos-ota-update status   # cek versi terpasang, config OTA, dan slot A/B RAUC
  haos-ota-update check    # cek apakah ada versi lebih baru di GitHub Releases
  haos-ota-update          # langsung cek & install update terbaru dari URL terkunci
  ```

## Cara Flash Awal & Build Lokal

1. **Instalasi Pertama**: Unduh `haos_zte-b860h-*.img.xz` dari **GitHub Releases** terbaru, lalu flash ke **microSD (>= 16 GB Class 10/A1)** atau **USB flash drive** memakai Rufus, BalenaEtcher, atau Raspberry Pi Imager. **Jangan flash ke eMMC internal.**
2. **Build Lokal (Linux / WSL2 + Docker, butuh >= 45–60 GB disk kosong)**:
   ```bash
   chmod +x scripts/apply-overlay.sh scripts/build-local.sh scripts/verify_overlay.py
   ./scripts/build-local.sh
   ```
