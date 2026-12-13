#!/usr/bin/env python3
"""RC4 integration candidate, starting from immutable original RC2 archive."""
import pathlib,subprocess,sys
kit,ci,docs=[pathlib.Path(x).resolve() for x in sys.argv[1:]]
subprocess.run([sys.executable,str(ci/"prepare-rc3.py"),str(kit),str(ci),str(docs)],check=True)
subprocess.run([sys.executable,str(ci/"patch-theme-restore.py"),str(kit)],check=True)
def replace(name,old,new):
    p=kit/name;s=p.read_text()
    if s.count(old)!=1:raise SystemExit(f"{name}: missing unique anchor: {old[:80]}")
    p.write_text(s.replace(old,new,1))
# The RC3 check used VERSION only, so it also rejected the fixed local build.
# Preserve rejection of unqualified RC1, including any old multilib copy.
replace("launch.sh",'''  ver=$(rpm -q --qf '%{VERSION}' mangohud 2>/dev/null) || { echo "Use um RPM Fedora de MangoHud validado"; exit 1; }
  case "$ver" in 0.8.3~rc1|0.8.3-rc1|0.8.3rc1) echo "MangoHud RC1 afetado: logging bloqueado. Atualize e qualifique o pacote."; exit 2;; esac''','''  bash "$root/hud-qualify.sh" || exit 2''')
replace("dashboard.py","v6.0 RC3","v6.0 RC4")
replace("dashboard.py","Manual RC3","Manual RC4")
replace("dashboard.py","Use somente após validar uma versão corrigida do RPM MangoHud. RC1 é bloqueada. Continuar?","Use somente após qualificar o MangoHud. Versões RC1 não corrigidas e misturas de arquitetura são bloqueadas. Continuar?")
(kit/"hud-qualify.sh").write_text("""#!/usr/bin/env bash
set -euo pipefail
# This is a runtime eligibility guard, not proof of physical benchmark quality.
entries=$(rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\\\\n' mangohud 2>/dev/null) || { echo 'Instale um RPM MangoHud validado.'; exit 1; }
[[ -n "$entries" ]] || exit 1
count=0; fixed=0
while IFS= read -r entry; do
  [[ -n "$entry" ]] || exit 1
  count=$((count+1))
  case "$entry" in
    0.8.3~rc1-4.vaio1.fc45.x86_64) fixed=$((fixed+1));;
    0.8.3~rc1-*|0.8.3-rc1-*|0.8.3rc1-*) echo "MangoHud afetado ou nao qualificado: $entry"; exit 2;;
    *) ;;
  esac
done <<< "$entries"
if (( fixed > 0 )); then
  [[ "$count" == 1 && "$fixed" == 1 ]] || { echo 'Backport testado somente x86_64; nao misture builds ou arquiteturas.'; exit 2; }
  rpm -V mangohud || { echo 'Integridade do RPM instalado falhou.'; exit 2; }
  echo 'Backport x86_64 qualificado em Vulkan por software; GPU fisica ainda nao testada.'
else
  echo 'RPM diferente do RC1 conhecido; valide runtime e captura antes de comparar FPS.'
fi
""".replace("\\\\n","\\n"))
(kit/"RC4-NOTICE.md").write_text("""RC4 candidate: KDE appearance apply/restore verified in a real Plasma VM.
MangoHud software-qualified backport: 0.8.3~rc1-4.vaio1.fc45.x86_64, run 49131989712.
No automatic local RPM installation. Prefer a fixed official Fedora package; mixed or unqualified RC1 is blocked.
The included Fedora RPM may still be affected; default launches use no overlay.
The backport is not a signed Fedora binary and has no i686 or physical GPU qualification.
Full installed-disk and physical hardware approval remain separate gates.
""")
with (kit/"install-files.txt").open("a") as f:f.write("hud-qualify.sh\nRC4-NOTICE.md\n")
# No automatic theme change or power tuning on first boot.
subprocess.run(["bash","-n",str(kit/"system.sh")],check=True)
subprocess.run(["bash","-n",str(kit/"launch.sh")],check=True)
subprocess.run(["bash","-n",str(kit/"hud-qualify.sh")],check=True)
print("RC4 integration ready for preflight")
