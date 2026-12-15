# Home Assistant OS 18.5 untuk ZTE ZXV10 B860H (`zte-b860h`)

Board overlay Buildroot untuk membangun **Home Assistant OS (HAOS) 18.5** (`aarch64`, Linux `6.18.58`, U-Boot `2026.04`) agar bisa boot di STB **ZTE ZXV10 B860H** (Amlogic S905X / `meson-gxl`).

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
  - Karena `rtl8189fs` tidak ada di mainline Linux 6.18, paket Buildroot out-of-tree `zte-rtl8189fs` (`jwrdegoede/rtl8189ES_linux` commit `13bbdbc7`) sudah ditambahkan bersama `etc/modprobe.d/8189fs.conf` (`rtw_power_mgnt=0 rtw_enusbss=0`).
  - Varian B860H lain dan dongle WiFi USB juga tercakup: `brcmfmac` + `CONFIG_BRCMFMAC_SDIO=y` (AP6212/AP6330), `r8723bs` (`CONFIG_RTL8723BS=m` + `modprobe.d/r8723bs.conf`), `rtl8xxxu`, `rtw88`, `rtw89`, `rtl8821cu`, `rtl88x2bu`, serta firmware `linux-firmware`.
- **Bluetooth**:
  - Di varian B860H yang memakai chip RTL8189FTV, modul tersebut umumnya WiFi-only (pada log Armbian `hci_uart_bcm` mengalami timeout `0xfc18` karena tidak ada chip BT Broadcom di UART).
  - Seluruh stack Bluetooth tetap diaktifkan (`BR2_PACKAGE_BLUEZ5_UTILS=y`, `BR2_PACKAGE_BLUETOOTH_RTL8723=y`, `CONFIG_BT_HCIBTUSB*`, `CONFIG_BT_HCIBTSDIO`, `CONFIG_BT_HCIUART_BCM`/`RTL`/`H4`/`3WIRE`, serta firmware BT Broadcom/Realtek/Mediatek/Qualcomm) agar **dongle USB Bluetooth** maupun varian B860H dengan chip combo Broadcom/RTL8723BS langsung berfungsi.

## Cara Build

Full build HAOS membutuhkan **Linux + Docker + ~45–60 GB disk kosong**.

### Opsi A — GitHub Actions (Disarankan)
1. Push folder `haos-b860h/` ke repository GitHub baru.
2. Buka tab **Actions** → pilih workflow **Build HAOS for ZTE B860H** → klik **Run workflow** (default `haos_ref`: `18.5`).
3. Setelah selesai, download artifact `haos_zte-b860h-18.5.img.xz`, `.raucb`, dan `SHA256SUMS`.

### Opsi B — Build Lokal di Linux / WSL2 + Docker
```bash
chmod +x scripts/apply-overlay.sh scripts/build-local.sh scripts/verify_overlay.py
./scripts/build-local.sh
```
Hasil build akan muncul di `operating-system/output/images/haos_zte-b860h-18.5.img.xz`.

## Cara Flash & Menjalankan di STB ZTE B860H

1. Flash `haos_zte-b860h-18.5.img.xz` ke **microSD (disarankan >= 16 GB Class 10/A1)** atau **USB flash drive** menggunakan Rufus, BalenaEtcher, atau Raspberry Pi Imager.
2. **Jangan menulis image HAOS langsung ke eMMC internal** (layout partisi HAOS mulai di awal disk dan akan menimpa bootloader Amlogic di eMMC).
3. Jika STB sebelumnya sudah pernah menjalankan Armbian dari SD/USB, `aml_autoscript` di env U-Boot vendor sudah aktif—cukup colok microSD/USB lalu nyalakan STB. Jika belum pernah multiboot, aktifkan multiboot via metode reset/boot `aml_autoscript` STB B860H sekali.
4. Untuk debugging boot awal, sambungkan kabel USB-TTL ke header UART STB (`115200 8N1`, `ttyAML0`) atau pantau output HDMI (`tty0`).
