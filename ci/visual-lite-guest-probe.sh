#!/usr/bin/env bash
# Test visual-lite in a disposable RC4 KDE session. No physical tuning.
set -euo pipefail
[[ $EUID != 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(findmnt -n -o FSTYPE /) == overlay && $XDG_CURRENT_DESKTOP == *KDE* ]]
exec > >(sudo tee /dev/ttyS0) 2>&1
trap 'rc=$?; echo VAIO_THEME_EXIT=$rc' EXIT
seed=/mnt/vaioqa
tmp=$(mktemp -d)
qdb(){ for q in qdbus6 qdbus-qt6 /usr/lib64/qt6/bin/qdbus qdbus; do if command -v "$q" >/dev/null; then "$q" "$@"; return; fi; done; return 1; }
panels(){ qdb org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'var p=panels(); var s=[]; for(var i=0;i<p.length;i++)s.push(p[i].location); print(s.sort().join(","));'; }
effects(){ qdb org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects || true; }
capture(){ python3 "$seed/resource-lab.py" capture --profile "$1" --scenario idle --host-tag ci-qemu --display virtual --workload plasma-konsole --seconds 30 --interval 5 --output "$tmp/$1.json"; }
before=$(panels)
color=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)
python3 "$seed/visual-lite.py" status > "$tmp/before-status.json"
cat "$tmp/before-status.json"
effects
capture baseline
python3 "$seed/visual-lite.py" apply --yes
python3 "$seed/visual-lite.py" status | tee "$tmp/after-status.json"
python3 - "$tmp/after-status.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert d["restore_available"] and set(d["settings"].values())=={"false"}
PY
[[ $(panels) == "$before" && $(kreadconfig6 --file kdeglobals --group General --key ColorScheme) == "$color" ]]
echo VAIO_THEME_APPLIED
effects
capture light
python3 "$seed/visual-lite.py" restore --yes
python3 "$seed/visual-lite.py" status > "$tmp/restored-status.json"
cat "$tmp/restored-status.json"
cmp "$tmp/before-status.json" "$tmp/restored-status.json"
[[ $(panels) == "$before" && $(kreadconfig6 --file kdeglobals --group General --key ColorScheme) == "$color" ]]
systemctl --user is-active --quiet plasma-plasmashell.service
python3 "$seed/resource-lab.py" compare "$tmp/baseline.json" "$tmp/light.json"
echo VAIO_VISUAL_BASELINE_BEGIN;cat "$tmp/baseline.json";echo VAIO_VISUAL_BASELINE_END
echo VAIO_VISUAL_LIGHT_BEGIN;cat "$tmp/light.json";echo VAIO_VISUAL_LIGHT_END
echo VAIO_THEME_APPLY_RESTORE_PASS
