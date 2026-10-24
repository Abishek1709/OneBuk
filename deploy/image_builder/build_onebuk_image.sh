#!/usr/bin/env bash
# OneBuk Learning OS — Automated Bare-Metal SD Card Image Builder
# Constructs a flashable OneBuk-OS-v2.0-Pi4-arm64.img.xz from official Raspberry Pi OS Lite
# Run on an x86_64 or ARM64 Linux build host with root privileges

set -eo pipefail

BASE_URL="https://downloads.raspberrypi.com/raspios_lite_arm64/images"
IMAGE_DATE="2024-07-04"
IMAGE_FILE="${IMAGE_DATE}-raspios-bookworm-arm64-lite.img.xz"
WORKDIR="/tmp/onebuk_builder"
OUTPUT_DIR="${PWD}/dist_images"
FINAL_IMAGE_NAME="OneBuk-OS-v2.0-Pi4-arm64.img"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "=========================================================="
echo " OneBuk OS — Bare-Metal SD Card Image Builder"
echo " Target Platform: Raspberry Pi 4 Model B (64-bit ARM)"
echo " Repository Root: ${REPO_ROOT}"
echo "=========================================================="

if [ "$EUID" -ne 0 ]; then
  echo "Error: Image construction requires root privileges (loopback & chroot)." >&2
  exit 1
fi

# 1. Check Build Host Dependencies
echo "[1/8] Verifying build dependencies..."
REQUIRED_TOOLS=("curl" "xz" "losetup" "parted" "e2fsck" "resize2fs" "qemu-aarch64-static")
for tool in "${REQUIRED_TOOLS[@]}"; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Error: Required tool '${tool}' is missing. Install with: apt install qemu-user-static binfmt-support xz-utils parted" >&2
    exit 1
  fi
done

mkdir -p "${WORKDIR}" "${OUTPUT_DIR}"
cd "${WORKDIR}"

# 2. Download and Extract Base Image
RAW_IMG="${IMAGE_DATE}-raspios-bookworm-arm64-lite.img"
if [ ! -f "${RAW_IMG}" ]; then
  if [ ! -f "${IMAGE_FILE}" ]; then
    echo "[2/8] Downloading official Raspberry Pi OS Lite (64-bit Bookworm)..."
    curl -L -o "${IMAGE_FILE}" "${BASE_URL}/raspios_lite_arm64-${IMAGE_DATE}/${IMAGE_FILE}"
  fi
  echo "[2/8] Decompressing base image..."
  xz -dk "${IMAGE_FILE}"
fi

cp "${RAW_IMG}" "${FINAL_IMAGE_NAME}"

# 3. Expand Image File by +4.5GB
echo "[3/8] Expanding disk image (+4608MB) to accommodate OneBuk OS and Gemma weights..."
dd if=/dev/zero bs=1M count=4608 >> "${FINAL_IMAGE_NAME}"

# Expand Partition 2 using parted
parted "${FINAL_IMAGE_NAME}" resizepart 2 100%

# 4. Loopback Mount Partitions
echo "[4/8] Mapping loopback device partitions..."
LOOP_DEV=$(losetup -Pf --show "${FINAL_IMAGE_NAME}")
echo "Attached image to ${LOOP_DEV}"

e2fsck -f -p "${LOOP_DEV}p2" || true
resize2fs "${LOOP_DEV}p2"

MOUNT_DIR="${WORKDIR}/mnt_root"
mkdir -p "${MOUNT_DIR}"
mount "${LOOP_DEV}p2" "${MOUNT_DIR}"

# Check whether boot is at /boot or /boot/firmware in Bookworm
BOOT_MOUNT="${MOUNT_DIR}/boot/firmware"
if [ ! -d "${BOOT_MOUNT}" ]; then
  BOOT_MOUNT="${MOUNT_DIR}/boot"
fi
mount "${LOOP_DEV}p1" "${BOOT_MOUNT}"

# 5. Inject Codebase & Boot Configurations
echo "[5/8] Injecting OneBuk codebase into target rootfs (/opt/onebuk)..."
mkdir -p "${MOUNT_DIR}/opt/onebuk"
rsync -a --exclude='.git' --exclude='node_modules' --exclude='ai_env' --exclude='__pycache__' \
  "${REPO_ROOT}/" "${MOUNT_DIR}/opt/onebuk/"

# Inject config.txt and cmdline.txt
echo "Overwriting firmware config.txt and cmdline.txt..."
cp "${REPO_ROOT}/deploy/config/config.txt" "${BOOT_MOUNT}/config.txt"
cp "${REPO_ROOT}/deploy/config/cmdline.txt" "${BOOT_MOUNT}/cmdline.txt"

# 6. Setup QEMU Static Chroot
echo "[6/8] Entering ARM64 chroot via qemu-aarch64-static to provision appliance..."
cp "$(which qemu-aarch64-static)" "${MOUNT_DIR}/usr/bin/"

# Bind mount pseudo-filesystems
mount --bind /dev "${MOUNT_DIR}/dev"
mount --bind /proc "${MOUNT_DIR}/proc"
mount --bind /sys "${MOUNT_DIR}/sys"
mount --bind /run "${MOUNT_DIR}/run"

# Execute master provisioning script inside chroot
chroot "${MOUNT_DIR}" /bin/bash /opt/onebuk/deploy/provision/setup_appliance.sh

# Unmount pseudo-filesystems
umount -lf "${MOUNT_DIR}/run" || true
umount -lf "${MOUNT_DIR}/sys" || true
umount -lf "${MOUNT_DIR}/proc" || true
umount -lf "${MOUNT_DIR}/dev" || true
rm -f "${MOUNT_DIR}/usr/bin/qemu-aarch64-static"

# 7. Unmount and Clean Loop Devices
echo "[7/8] Unmounting filesystems and releasing loop devices..."
umount "${BOOT_MOUNT}"
umount "${MOUNT_DIR}"
losetup -d "${LOOP_DEV}"

# 8. Compress Final Appliance Image
echo "[8/8] Compressing final image into ${OUTPUT_DIR}/${FINAL_IMAGE_NAME}.xz..."
mv "${FINAL_IMAGE_NAME}" "${OUTPUT_DIR}/"
cd "${OUTPUT_DIR}"

xz -z -T 0 -v "${FINAL_IMAGE_NAME}"
sha256sum "${FINAL_IMAGE_NAME}.xz" > "${FINAL_IMAGE_NAME}.xz.sha256"

echo "=========================================================="
echo " BUILD SUCCESSFUL!"
echo " Output Artifact: ${OUTPUT_DIR}/${FINAL_IMAGE_NAME}.xz"
echo " Checksum:        $(cat "${FINAL_IMAGE_NAME}.xz.sha256")"
echo " Ready for flashing with Raspberry Pi Imager or dd."
echo "=========================================================="
exit 0
