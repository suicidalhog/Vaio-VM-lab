#!/usr/bin/env bash
# KDE desktop integration in an isolated live VM only; no physical hardware tuning.
set -euo pipefail
[[ $EUID != 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(findmnt -n -o FSTYPE /) == overlay && $XDG_CURRENT_DESKTOP == *KDE* ]]
exec > >(sudo tee /dev/ttyS0) 2>&1
trap 'rc=$?; echo VAIO_THEME_EXIT=$rc' EXIT
echo VAIO_THEME_START
bash /opt/vaio-gaming-kit/setup.sh --profiles-only
root="$HOME/.local/share/vaio-gaming"
conf="$HOME/.config"
state="$HOME/.local/state/vaio-gaming"
qdb(){
  for q in qdbus6 qdbus-qt6 /usr/lib64/qt6/bin/qdbus qdbus; do
    if command -v "$q" >/dev/null; then "$q" "$@"; return; fi
  done
  return 1
}
panels(){
 qdb org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'var p=panels(); var s=[]; for(var i=0;i<p.length;i++)s.push(p[i].location); print(s.sort().join(","));'
}
systemctl --user is-active --quiet plasma-plasmashell.service
echo BEFORE_PANEL_QUERY
panels
printf 's\n' | bash "$root/system.sh" appearance
sleep 4
test -d "$state/plasma-original"
kreadconfig6 --file kdeglobals --group General --key ColorScheme | tee /tmp/vaio-theme-color
grep -Fx BreezeDark /tmp/vaio-theme-color
echo APPLIED_PANEL_QUERY
panels
# Confirm both a top and bottom panel through actual Plasma scripting output.
layout=$(panels)
[[ $layout == *top* && $layout == *bottom* ]]
echo VAIO_THEME_APPLIED
sleep 4
printf 's\n' | bash "$root/system.sh" restore-appearance
sleep 6
systemctl --user is-active --quiet plasma-plasmashell.service
echo RESTORED_PANEL_QUERY
panels
# Verify restored color setting if original was present, plus the pre-restore backup.
test -d "$state/plasma-original"
find "$state" -maxdepth 1 -name 'plasma-pre-restore.*' | grep .
if [[ -f "$state/plasma-original/kdeglobals" ]]; then
  original=$(kreadconfig6 --file "$state/plasma-original/kdeglobals" --group General --key ColorScheme)
  current=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)
  [[ $original == "$current" ]]
fi
echo VAIO_THEME_APPLY_RESTORE_PASS
