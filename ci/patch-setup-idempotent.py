#!/usr/bin/env python3
"""Reduce unnecessary installation writes; patch only a copy of the kit."""
import pathlib,sys
p=pathlib.Path(sys.argv[1])/"setup.sh"
s=p.read_text()
start=s.index("# Copy only our own named files; keep prior versions.")
end=s.index("echo 'Perfis locais instalados.",start)
s=s[:start]+'''# Write and back up only changed files. Identical setup is a no-op.
backup="$root/backups/$(date +%Y%m%d-%H%M%S)-$$"
changed=0
unchanged=0
# Serialize local setup invocations (util-linux is present in Fedora).
exec 9>"$root/.setup.lock"
flock -n 9 || { echo "Outra instalacao em curso"; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
copy_if_changed(){
  local src=$1 dst=$2 mode=$3 saved=$4
  [[ -f "$src" && ! -L "$src" ]] || { echo "Origem invalida: $src"; exit 1; }
  [[ ! -L "$dst" && ( ! -e "$dst" || -f "$dst" ) ]] || { echo "Destino invalido: $dst"; exit 1; }
  if [[ -f "$dst" ]]; then
    local src_hash dst_hash dst_mode
    src_hash=$(sha256sum < "$src")
    dst_hash=$(sha256sum < "$dst")
    dst_mode=$(stat -c %a -- "$dst")
    if [[ "$src_hash" == "$dst_hash" && "$dst_mode" == "$mode" ]]; then
      unchanged=$((unchanged+1)); return
    fi
  fi
  if [[ -f "$dst" ]]; then
    mkdir -p -- "$backup"
    cp -a -- "$dst" "$backup/$saved"
  fi
  # Atomic replacement on the destination filesystem. Preserve old file on failure.
  local staged
  staged=$(mktemp -- "$(dirname -- "$dst")/.vaio-install.XXXXXXXX")
  if ! install -m "$mode" -- "$src" "$staged" || ! mv -fT -- "$staged" "$dst"; then
    rm -f -- "$staged"
    echo "Falha de gravacao: $dst"; exit 1
  fi
  changed=$((changed+1))
}
while IFS= read -r f; do
  if [[ "$base" != "$root" ]]; then copy_if_changed "$base/$f" "$root/$f" 755 "$f"; fi
done < "$base/install-files.txt"
printf '#!/usr/bin/env bash\\nexec "$HOME/.local/share/vaio-gaming/menu.sh" "$@"\\n' > "$tmp/menu-wrapper"
copy_if_changed "$tmp/menu-wrapper" "$root/menu-wrapper" 600 menu-wrapper
copy_if_changed "$tmp/menu-wrapper" "$HOME/.local/bin/vaio-gaming" 755 vaio-gaming
printf '#!/usr/bin/env bash\\nexec python3 "$HOME/.local/share/vaio-gaming/dashboard.py" "$@"\\n' > "$tmp/gui-wrapper"
copy_if_changed "$tmp/gui-wrapper" "$root/gui-wrapper" 600 gui-wrapper
copy_if_changed "$tmp/gui-wrapper" "$HOME/.local/bin/vaio-control-center" 755 vaio-control-center
mkdir -p "$HOME/.local/share/applications"
cat > "$tmp/vaio-control-center.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=VAIO Control Center
Comment=Gaming, hardware e benchmarks
Exec="$HOME/.local/bin/vaio-control-center"
Icon=utilities-system-monitor
Terminal=false
Categories=System;Utility;
DESKTOP
copy_if_changed "$tmp/vaio-control-center.desktop" "$HOME/.local/share/applications/vaio-control-center.desktop" 600 vaio-control-center.desktop
printf 'Setup: %s arquivo(s) gravado(s), %s identico(s) preservado(s).\\\\n' "$changed" "$unchanged"
'''.replace("\\\\n","\\n")+s[end:]
p.write_text(s)
