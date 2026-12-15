#!/usr/bin/bash
# QA seed only. Launch the existing graphical installer in the actual Live user's
# systemd session; never type commands into a possibly focused wallet dialog.
set -euo pipefail
exec >/dev/ttyS0 2>&1
trap 'rc=$?; echo VAIO_CI_LAUNCH_SERVICE_EXIT=$rc' EXIT
[[ $EUID == 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(findmnt -n -o FSTYPE /) == overlay ]]
[[ $(systemd-detect-virt) == kvm || $(systemd-detect-virt) == qemu ]]
user=$1
[[ "$user" =~ ^[a-zA-Z_][a-zA-Z0-9_-]*$ && "$user" != root ]]
uid=$(id -u "$user")
[[ $uid -ge 1000 && -S /run/user/$uid/bus ]]
# A root-owned marker from the serial handshake gates this one launch.
for i in $(seq 1 60); do
  [[ -f /run/vaio-ci-ping-ok ]] && break
  sleep 1
done
[[ -f /run/vaio-ci-ping-ok && ! -L /run/vaio-ci-ping-ok && $(stat -c %u /run/vaio-ci-ping-ok) == 0 ]]
launcher=$(command -v liveinst)
[[ -x "$launcher" ]]
as_user(){ runuser -u "$user" -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" "$@"; }
# Check graphical environment rather than invent a display socket.
as_user systemctl --user show-environment | grep -Eq '^(WAYLAND_DISPLAY|DISPLAY)='
echo VAIO_CI_INSTALLER_LAUNCH_REQUESTED
as_user systemd-run --user --unit=vaio-ci-liveinst --collect "$launcher"
for i in $(seq 1 240); do
  if [[ -f /run/anaconda/backend_ready ]]; then
    echo VAIO_CI_INSTALLER_LAUNCH_BACKEND_READY
    exit 0
  fi
  sleep 1
done
echo VAIO_CI_INSTALLER_LAUNCH_TIMEOUT
as_user journalctl --user -u vaio-ci-liveinst.service -n 50 --no-pager || true
exit 1
