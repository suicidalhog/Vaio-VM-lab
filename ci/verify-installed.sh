#!/usr/bin/env bash
# Run inside installed Fedora as ordinary user, not during Live session.
set -euo pipefail
[[ $EUID != 0 ]] || { echo "Run as ordinary desktop user"; exit 2; }
out=${1:-"$HOME/vaio-install-evidence-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -- "$out"
exec > >(tee "$out/verification.txt") 2>&1
fail=0
check() { local label=$1; shift; echo "=== $label ==="; if "$@"; then echo PASS; else echo FAIL; fail=1; fi; }
check fedora45 grep -Fx 'VERSION_ID=45' /etc/os-release
check uefi test -d /sys/firmware/efi
rootfs=$(findmnt -n -o FSTYPE /)
rootsrc=$(findmnt -n -o SOURCE /)
echo "root=$rootsrc type=$rootfs"
case "$rootfs" in overlay|tmpfs|squashfs|erofs) echo "FAIL: root appears to be Live"; fail=1;; esac
check installed-root test -e /etc/fstab
lsblk -o NAME,TYPE,FSTYPE,SIZE,MOUNTPOINTS
check desktop-manager systemctl is-active display-manager.service
check desktop-session test -n "${XDG_CURRENT_DESKTOP:-}"
printf 'desktop=%s\nsession=%s\n' "${XDG_CURRENT_DESKTOP:-unknown}" "${XDG_SESSION_TYPE:-unknown}"
check packages rpm -q gamescope mangohud gamemode goverlay vulkan-tools mesa-vulkan-drivers qt6-qtbase qt6-qtdeclarative lm_sensors python3-tkinter stress-ng btop nvtop
check bundled-payload test -f /opt/vaio-gaming-kit/PAYLOAD.sha256
check payload-integrity bash -c 'cd /opt/vaio-gaming-kit && sha256sum -c PAYLOAD.sha256'
check local-install bash /opt/vaio-gaming-kit/setup.sh --profiles-only
check local-launcher test -x "$HOME/.local/bin/vaio-control-center"
check gui-smoke timeout 90s xvfb-run -a -s '-screen 0 2560x1440x24' "$HOME/.local/bin/vaio-control-center" --smoke-test
# Informational only: actual graphics and hardware are not validated by these probes.
vulkaninfo --summary > "$out/vulkan.txt" 2>&1 || true
free -h > "$out/memory.txt"
swapon --show > "$out/swap.txt"
if command -v mokutil >/dev/null; then mokutil --sb-state > "$out/secure-boot.txt" 2>&1 || true; fi
if (( fail )); then echo "POST_INSTALL_FAIL"; exit 1; fi
echo "POST_INSTALL_PASS"
echo "Manual confirmation still required: installed through Anaconda, ISO detached, disk-only reboot, KDE login, macOS theme apply/restore."
