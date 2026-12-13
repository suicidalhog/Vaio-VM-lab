#!/usr/bin/env bash
# Read-only accessibility diagnosis on disposable Live guest.
set -euo pipefail
[[ $EUID != 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(findmnt -n -o FSTYPE /) == overlay ]]
exec > >(sudo tee /dev/ttyS0) 2>&1
trap 'rc=$?; echo VAIO_A11Y_DIAGNOSTIC_EXIT=$rc; echo VAIO_A11Y_DIAGNOSTIC_DONE' EXIT
echo VAIO_A11Y_DIAGNOSTIC_BEGIN
ps -eo user,comm | grep -E 'anaconda|cockpit|firefox|chrom|webkit|at-spi' || true
rpm -q python3-pyatspi at-spi2-core anaconda-webui
busctl --user list --no-pager | grep -E 'a11y|atspi' || true
if [[ -f /run/anaconda/backend_ready ]]; then echo VAIO_BACKEND_READY; fi
if [[ -f /tmp/anaconda-atspibusaddr ]]; then echo VAIO_INSTALLER_ATSPI_ADDRESS_PRESENT; fi
cat > /tmp/vaio-a11y-inventory.py <<'PY'
import json,pyatspi
d=pyatspi.Registry.getDesktop(0)
def walk(root):
    stack=[root];out=[];count=0
    while stack and count<2500:
        x=stack.pop();count+=1
        try:
            name=(x.name or "")[:180]
            role=x.getRoleName()
            if name and role not in {"password text","text"}:
                out.append({"role":role,"name":name})
            stack.extend(x.getChildAtIndex(i) for i in reversed(range(x.childCount)))
        except Exception:pass
    return out[:350]
for app in d:
    try:print("VAIO_ATSPI_APP "+json.dumps({"name":app.name,"nodes":walk(app)},ensure_ascii=True),flush=True)
    except Exception as e:print(type(e).__name__,flush=True)
PY
timeout 25 python3 -u /tmp/vaio-a11y-inventory.py || true
if [[ -r /tmp/anaconda-atspibusaddr ]]; then
  addr=$(cat /tmp/anaconda-atspibusaddr)
  # The root-owned installer may use its own bus; do not print the bus address.
  if [[ "$addr" == unix:* ]]; then
    timeout 25 sudo env AT_SPI_BUS_ADDRESS="$addr" python3 -u /tmp/vaio-a11y-inventory.py || true
  fi
fi
rm -f /tmp/vaio-a11y-inventory.py
