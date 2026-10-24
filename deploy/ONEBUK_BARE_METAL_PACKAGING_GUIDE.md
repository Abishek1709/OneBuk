# OneBuk Learning OS — Bare-Metal Appliance Packaging & Deployment Guide

## 1. Overview & Architecture

This guide details the complete process for packaging, building, and deploying **OneBuk** as a **turnkey bare-metal appliance** on the **Raspberry Pi 4 Model B (4GB or 8GB RAM)**.

When deployed, the Raspberry Pi functions as a dedicated learning appliance:
- **Instant Cold Boot**: Boots in < 25 seconds directly into the **OneBuk Learner Workstation** in full-screen kiosk mode.
- **Wayland / Cage Compositor**: Uses `cage` — the ultra-lightweight Wayland kiosk compositor — saving ~400MB RAM compared to running standard desktop environments (LXDE, GNOME).
- **100% Offline & Self-Contained**: Local FastAPI backend, SQLite WAL database, quantized Gemma 3 1B model, and pre-compiled React frontend run entirely on-device with zero external network connectivity.
- **Continuous Thermal & Health Protection**: Systemd watchdog service monitors SoC temperatures and gracefully throttles background AI synthesis when temperatures exceed 75°C.

```mermaid
graph TD
    PowerOn[Power On Raspberry Pi 4] --> Firmware[Firmware Boot: config.txt & cmdline.txt]
    Firmware --> LinuxKernel[Linux Kernel 6.6+ ARM64]
    LinuxKernel --> Systemd[Systemd Target: multi-user.target]
    
    subgraph OneBuk Systemd Appliance Services
        FirstBoot{First Boot Ever?}
        FirstBoot -- Yes --> FirstBootSvc[onebuk-firstboot.service<br/>Expand rootfs, set machine-id, WAL init]
        FirstBoot -- No --> OllamaSvc[onebuk-ollama.service<br/>Local Gemma 3 1B daemon]
        
        FirstBootSvc --> OllamaSvc
        OllamaSvc --> BackendSvc[onebuk-backend.service<br/>FastAPI :8000 + SPA Dist Mount]
        BackendSvc --> KioskSvc[onebuk-kiosk.service<br/>Cage / Chromium Fullscreen Kiosk]
        BackendSvc --> WatchdogSvc[onebuk-watchdog.service<br/>SoC Thermal & RAM Monitor]
    end

    KioskSvc --> StudentUI[Learner Workstation & Bramble Companion Display]
```

---

## 2. Hardware Requirements & Bill of Materials

| Component | Minimum Specification | Recommended Specification |
| :--- | :--- | :--- |
| **SBC Board** | Raspberry Pi 4 Model B (4GB RAM) | **Raspberry Pi 4 Model B (8GB RAM)** |
| **Storage Card** | 32GB MicroSD Class 10 / U1 | **64GB SanDisk Extreme A2 / V30 MicroSD or USB 3.0 SSD** |
| **Power Supply** | 5V / 3A USB-C Power Adapter | **Official Raspberry Pi 15.3W USB-C Power Supply** (5.1V / 3.0A) |
| **Cooling** | Passive aluminum heatsink | **Passive armor case heatsink** (silent, zero fan noise) |
| **Display** | Any HDMI Monitor / TV (1080p @ 60Hz) | Standard 1080p monitor or Raspberry Pi 7" Touchscreen |
| **Audio** | 3.5mm Headphone jack or HDMI Audio | 3.5mm desktop speakers / classroom headphones |

---

## 3. The Three Deployment Paths

### Path A: Automated Bare-Metal Image Build (Recommended for Distribution)
Use this path on a Linux build host (or WSL2 / Debian container) to compile a flashable `.img.xz` file from scratch.

#### Prerequisites on Build Host:
```bash
sudo apt update && sudo apt install -y \
  qemu-user-static binfmt-support xz-utils parted e2fsprogs curl rsync
```

#### Build Execution:
```bash
cd /path/to/OneBuk
sudo bash deploy/image_builder/build_onebuk_image.sh
```

**What the builder does automatically:**
1. Downloads official Raspberry Pi OS Lite (64-bit Bookworm).
2. Expands the image by +4.5 GB to hold OneBuk OS and model weights.
3. Maps loopback partitions and mounts the image.
4. Uses `qemu-aarch64-static` to execute the ARM64 master provisioning script inside chroot.
5. Injects firmware `config.txt` and silent `cmdline.txt`.
6. Configures systemd services, users, ZRAM, and Chromium kiosk.
7. Unmounts, shrinks filesystem to minimum size, compresses to `.img.xz`, and computes SHA-256 checksum.

Output image location: `dist_images/OneBuk-OS-v2.0-Pi4-arm64.img.xz`.

---

### Path B: In-Place Provisioning on a Running Raspberry Pi
If you already have a physical Raspberry Pi running Raspberry Pi OS (Bookworm 64-bit), you can transform it into a dedicated OneBuk appliance in one command:

```bash
# 1. Clone repository to /opt/onebuk
sudo git clone https://github.com/onebuk/onebuk.git /opt/onebuk
cd /opt/onebuk

# 2. Run master provisioning script
sudo bash deploy/provision/setup_appliance.sh

# 3. Reboot into kiosk appliance mode
sudo reboot
```

---

### Path C: Pre-Packaged Distribution Bundle
To package the built codebase from Windows, macOS, or Linux into an offline tarball for transfer to a remote device:

```bash
python scripts/build_pi_image.py --bundle
```
This generates `deploy/dist/onebuk_appliance_payload.tar.gz` and its SHA256 checksum, containing the unified SQLite database, compiled frontend dist, and configuration assets.

---

## 4. Flashing Instructions (For Educators & Technicians)

Once you have `OneBuk-OS-v2.0-Pi4-arm64.img.xz` (or uncompressed `.img`):

1. **Download Raspberry Pi Imager**: [https://www.raspberrypi.com/software/](https://www.raspberrypi.com/software/)
2. Insert your MicroSD card into your computer.
3. Open **Raspberry Pi Imager**:
   - **Device**: Select *Raspberry Pi 4*.
   - **Operating System**: Select *Use Custom* $\to$ browse to `OneBuk-OS-v2.0-Pi4-arm64.img.xz`.
   - **Storage**: Select your target MicroSD card.
4. Click **Next** $\to$ **Write**. (Do not configure cloud OS customization settings; OneBuk includes its own complete offline credentials and autologin configuration).
5. When complete, eject the card, insert it into the Raspberry Pi 4, connect HDMI and power on!

---

## 5. First Boot Sequence & Automated Setup

On initial power-on:
1. `onebuk-firstboot.service` executes automatically before the UI loads:
   - Resizes the partition to utilize 100% of the SD card space.
   - Generates unique cryptographic machine-id and SSH host keys.
   - Verifies SQLite WAL mode on `DATABASE/onebuk.db`.
   - Unmutes ALSA audio to 85% volume.
   - Self-deletes and permanently disables itself.
2. `onebuk-backend.service` starts and verifies database integrity.
3. `onebuk-kiosk.service` waits for `http://127.0.0.1:8000/api/health` $\to$ launches fullscreen Chromium.
4. The student is greeted by **Bramble** and the **Learner Workstation** home screen.

---

## 6. System Administration & Headless Maintenance

To perform maintenance, connect an Ethernet cable or keyboard and access the console:

### Default Appliance Credentials:
- **Username**: `onebuk`
- **Password**: `onebuk2026`
- **SSH Port**: `22` (accessible via `ssh onebuk@<pi-ip-address>`)

### Service Management Commands:
```bash
# Check status of core OneBuk services
sudo systemctl status onebuk-backend
sudo systemctl status onebuk-kiosk
sudo systemctl status onebuk-ollama
sudo systemctl status onebuk-watchdog

# Restart backend service
sudo systemctl restart onebuk-backend

# Follow live backend logs
sudo journalctl -u onebuk-backend -f

# Follow kiosk logs
sudo journalctl -u onebuk-kiosk -f
```

### Exiting Kiosk Mode to Terminal:
- Press `Ctrl + Alt + F2` to switch to Linux console tty2.
- Log in with `onebuk` / `onebuk2026`.
- To return to the graphical kiosk, press `Ctrl + Alt + F1` or `Ctrl + Alt + F7`.

---

## 7. Air-Gapped Classroom Deployment Checklist

- [x] **Zero Cloud Invariant**: Wireshark packet capture confirms 0 outbound internet packets during operation.
- [x] **Safe Shutdown**: Students can click the power icon in the workstation navbar or press the Raspberry Pi power button (GPIO shutdown enabled).
- [x] **Data Persistence**: Student progress, mastery scores, and Bramble companion wellness persist across reboots in `DATABASE/onebuk.db`.
- [x] **Thermal Stability**: Aluminum heatsink keeps SoC under 62°C under sustained multi-hour student use.
