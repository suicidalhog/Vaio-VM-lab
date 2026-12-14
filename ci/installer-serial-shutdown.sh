#!/usr/bin/env bash
# CI-only, one-shot shutdown control on the SECOND virtual serial port.
# This file is mounted from the read-only QA seed, never shipped in the ISO.
set -euo pipefail
exec >/dev/ttyS0 2>&1
trap 'rc=$?; echo VAIO_CI_SHUTDOWN_SERVICE_EXIT=$rc' EXIT
set -x
[[ $EUID == 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(findmnt -n -o FSTYPE /) == overlay ]]
[[ $(systemd-detect-virt) == kvm || $(systemd-detect-virt) == qemu ]]
[[ -c /dev/ttyS1 && -c /dev/ttyS0 ]]
# Reuse the exact disposable-disk preflight before accepting any command.
python3 - <<'PY'
import json,subprocess,pathlib
d=json.loads(subprocess.check_output(["lsblk","-b","-J","-o","NAME,TYPE,SIZE,RO"],text=True))
disks=[x for x in d["blockdevices"] if x["type"]=="disk" and not (x["name"].startswith("zram") and pathlib.Path("/sys/class/block",x["name"],"comp_algorithm").is_file())]
assert len(disks)==1 and disks[0]["name"]=="vda" and int(disks[0]["size"])==64*1024**3 and not disks[0]["ro"] and not disks[0].get("children")
PY
stty -F /dev/ttyS1 115200 raw -echo clocal -crtscts
exec 3<> /dev/ttyS1
set +x
echo VAIO_CI_SHUTDOWN_CHANNEL_READY >/dev/ttyS0
IFS= read -r -t 120 action <&3
[[ "$action" == VAIO_CI_PING ]]
echo VAIO_CI_SERIAL_PING_ACK
IFS= read -r -t 2400 action <&3
echo VAIO_CI_SERIAL_COMMAND_RECEIVED
[[ "$action" == VAIO_CI_SYNC_POWEROFF ]]
# Host sends the single allowed command only after the Anaconda success marker.
[[ -f /run/anaconda/backend_ready ]]
sync
echo VAIO_CI_SYNC_POWEROFF_REQUESTED >/dev/ttyS0
systemctl --no-block poweroff
