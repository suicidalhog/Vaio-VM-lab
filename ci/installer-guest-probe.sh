#!/usr/bin/env bash
# Executed only inside the isolated installer test guest. Read-only disk inspection.
set -euo pipefail
[[ $EUID == 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
systemd-detect-virt --quiet
[[ $(findmnt -n -o FSTYPE /) == overlay ]]
exec >/dev/ttyS0 2>&1
echo VAIO_INSTALLER_DISCOVERY_BEGIN
lsblk -d -o NAME,TYPE,SIZE,RO,MODEL
python3 - <<'PY'
import json,subprocess
d=json.loads(subprocess.check_output(["lsblk","-d","-b","-J","-o","NAME,TYPE,SIZE,RO"],text=True))
from pathlib import Path
disks=[x for x in d["blockdevices"] if x["type"]=="disk" and not (x["name"].startswith("zram") and Path("/sys/class/block",x["name"],"comp_algorithm").is_file())]
assert len(disks)==1 and disks[0]["name"]=="vda" and int(disks[0]["size"])==64*1024**3,disks
assert not disks[0]["ro"]
PY
rpm -q anaconda anaconda-live anaconda-webui cockpit-ws || true
test -x "$(command -v liveinst)"
grep -E '^Exec=' /usr/share/applications/liveinst.desktop || true
rpm -q python3-pyatspi at-spi2-core python3-gobject || true
echo VAIO_INSTALLER_DISK_PREFLIGHT_PASS
# Observe Anaconda's documented backend-ready flag and process. Do not choose a disk or install.
nohup bash -c '
exec >/dev/ttyS0 2>&1
for i in $(seq 1 180); do
  if [[ -f /run/anaconda/backend_ready ]]; then
    echo VAIO_ANACONDA_BACKEND_READY
    ps -eo comm | grep -E "anaconda|cockpit|firefox" || true
    echo VAIO_INSTALLER_DISCOVERY_PASS
    exit 0
  fi
  sleep 1
done
echo VAIO_INSTALLER_BACKEND_TIMEOUT
' </dev/null >/tmp/vaio-installer-watch.log 2>&1 &
echo VAIO_INSTALLER_DISCOVERY_WATCHER_STARTED
