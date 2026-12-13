#!/usr/bin/env python3
"""Prepare reversible KDE color restoration on a copy of the kit (not system files)."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"system.sh"
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise SystemExit("Unexpected restore patch anchor: "+old)
    s=s.replace(old,new,1)
replace(' mv "$tmp" "$state/plasma-original"', ''' # Save effective scheme before changing the session, even when inherited.
 kreadconfig6 --file kdeglobals --group General --key ColorScheme > "$tmp/effective-colorscheme"
 mv "$tmp" "$state/plasma-original"''')
replace('  # Save current appearance too, before restoring original.', '''  # Check all original entries before stopping or changing Plasma.
  for f in "$\{files[@]\}"; do
   [[ -f "$state/plasma-original/$f" || -f "$state/plasma-original/$f.absent" ]] || { echo "Backup incompleto: $f"; exit 1; }
  done
  # Save current appearance too, before restoring original.'''.replace("\\{","{").replace("\\}","}"))
replace('  for f in "$\{files[@]\}"; do\n   if [[ -f "$state/plasma-original/$f" ]]; then cp -p -- "$state/plasma-original/$f" "$conf/$f"; elif [[ -f "$state/plasma-original/$f.absent" ]]; then rm -f -- "$conf/$f"; else exit 1; fi\n  done\n  echo \'Restaurado. Saia e entre na sessao para recarregar cores.\';;'.replace("\\{","{").replace("\\}","}").replace("\\n","\n").replace("\\'","'"), '''  scheme=""
  if [[ -f "$state/plasma-original/effective-colorscheme" ]]; then
   scheme=$(cat "$state/plasma-original/effective-colorscheme")
  elif [[ -f "$state/plasma-original/kdeglobals" ]]; then
   scheme=$(kreadconfig6 --file "$state/plasma-original/kdeglobals" --group General --key ColorScheme)
  fi
  # Notify running Qt clients using the captured original scheme first, then
  # restore exact snapshots (including any custom palette/accent overrides).
  if [[ -n "$scheme" ]]; then
   plasma-apply-colorscheme "$scheme" || echo "Aviso: nao foi possivel reaplicar esquema; restaurando arquivos."
  fi
  for f in "$\{files[@]\}"; do
   if [[ -f "$state/plasma-original/$f" ]]; then
    cp -p -- "$state/plasma-original/$f" "$conf/$f"
    cmp -s "$state/plasma-original/$f" "$conf/$f"
   else
    rm -f -- "$conf/$f"
   fi
  done
  systemctl --user start plasma-plasmashell.service
  trap - EXIT
  if [[ -n "$scheme" ]]; then
   current=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)
   if [[ "$current" != "$scheme" ]]; then
    echo "Restauracao de cor pendente: esperado=$scheme atual=$current. Encerre e entre na sessao."
    exit 1
   fi
  fi
  echo 'Arquivos originais restaurados. Saia e entre na sessao para recarregar aplicativos abertos.';;'''.replace("\\{","{").replace("\\}","}"))
p.write_text(s)
print("KDE restore candidate patched; no changes to system-wide settings.")
