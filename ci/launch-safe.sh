#!/usr/bin/env bash
# Test-only Steam launcher without MangoHud; does not change CPU/PPT or game files.
set -euo pipefail
[[ $# -ge 4 ]] || { echo "Usage: launch-safe.sh poe1|poe2 baseline|game-mode|fsr|fsr-native|fg2-50|fg2-75|fg3-50 -- command ..."; exit 2; }
game=$1; profile=$2; shift 2
[[ $1 == -- ]] || exit 2
shift
[[ $# -gt 0 ]] || exit 2
case "$game" in poe1) w=1600; h=900;; poe2) w=1280; h=720;; *) exit 2;; esac
[[ ! -e /run/vaio-tuning/state.json ]] || { echo "Active hardware tuning: stop/restore before baseline test"; exit 2; }
export PATH="$HOME/.local/bin:$PATH"
unset MANGOHUD MANGOHUD_CONFIG MANGOHUD_CONFIGFILE LSFGVK_PROFILE LSFGVK_ENV
export DISABLE_MANGOHUD=1 DISABLE_LSFGVK=1
fg=
case "$profile" in
  baseline) ;;
  game-mode) command -v gamemoderun >/dev/null; set -- gamemoderun "$@";;
  fsr|fsr-native)
    command -v gamescope >/dev/null
    W=1920; H=1080
    [[ $profile != fsr-native ]] || { W=2560; H=1440; }
    set -- gamescope -w "$w" -h "$h" -W "$W" -H "$H" -F fsr -f -- "$@";;
  fg2-50) fg=VAIO-2x-50;;
  fg2-75) fg=VAIO-2x-75;;
  fg3-50) fg=VAIO-3x-50;;
  *) echo "Unknown profile"; exit 2;;
esac
if [[ -n $fg ]]; then
  command -v lsfg-vk-cli >/dev/null || { echo "Install and validate LSFG-VK first"; exit 1; }
  cfg="$HOME/.local/share/vaio-gaming/profiles.toml"
  [[ -f "$cfg" ]] || { echo "Run kit setup --profiles-only"; exit 1; }
  python3 - "$cfg" "$fg" <<'PY'
import sys,tomllib
with open(sys.argv[1],"rb") as f:d=tomllib.load(f)
assert d["version"]==2 and any(p["name"]==sys.argv[2] for p in d["profile"]), "Invalid LSFG profile"
PY
  unset DISABLE_LSFGVK
  export LSFGVK_CONFIG="$cfg" LSFGVK_PROFILE="$fg"
fi
# No MangoHud CSV: a smoke/visual test, not a quantitative performance benchmark.
printf 'VAIO smoke: %s / %s (no MangoHud, no hardware tuning)\n' "$game" "$profile" >&2
exec "$@"
