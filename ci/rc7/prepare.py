#!/usr/bin/env python3
"""Extend the pinned RC6 overlay before KIWI copies it. No host changes."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = "7689c93a08a0fd9d788fab247aac9bc17e5504d4c7982a54e55963e64d980455"


def manifest(kit):
    names = (kit/"install-files.txt").read_text().splitlines()
    if len(names) != len(set(names)):
        raise ValueError("Duplicate kit entry")
    data = "".join(hashlib.sha256((kit/n).read_bytes()).hexdigest()+"  "+n+"\n"
                   for n in sorted(names))
    return hashlib.sha256(data.encode()).hexdigest()


def replace(path, old, new):
    data = path.read_text()
    if data.count(old) != 1:
        raise ValueError("Stale anchor: " + old[:70])
    path.write_text(data.replace(old, new))


def prepare(kit):
    ci = HERE.parent
    subprocess.run([sys.executable, str(ci/"prepare-rc6.py"), str(kit),
                    str(ci), str(ci.parent/"docs")], check=True)
    if manifest(kit) != BASE:
        raise RuntimeError("Unreviewed RC6 base")
    gui = kit/"dashboard.py"
    replace(gui, "v6.0 RC6", "v6.0 RC7")
    replace(gui, "Manual RC6", "Guia de teste")
    replace(gui, "self.resource_tab();self.after", "self.resource_tab();self.maintenance_tab();self.after")
    replace(gui, "padding=(10,8)", "padding=(6,8),font=('Sans',10)")
    for old, new in [("Dashboard","Início"),("Jogos & gráficos","Jogos"),
                     ("Sistema & recuperação","Sistema"),("Cloud Gaming","Nuvem"),
                     ("Benchmarks","Testes")]:
        replace(gui, "self.tab("+repr(old)+")", "self.tab("+repr(new)+")")
    replace(gui, "('Atualizar Fedora','update')", "('Manutenção','maintenance')")
    replace(gui, "lambda a=action:self.terminal('system.sh',a)",
            "lambda a=action:self.tabs.select(self.maintenance_frame) if a=='maintenance' else self.terminal('system.sh',a)")
    replace(gui, "    def support_export(self):", """    def maintenance_tab(self):
        f=self.maintenance_frame=self.tab('Manutenção')
        def paragraph(text):
            ttk.Label(f,text=text,wraplength=735,foreground=MUTED,justify='left').pack(anchor='w',pady=(4,6))
        def heading(text):
            ttk.Label(f,text=text,foreground=ACCENT,font=('Sans',13,'bold')).pack(anchor='w',pady=(8,0))
        def action(label,key):
            return (label,lambda:self.terminal('/opt/vaio-gaming-kit/maintenance.py',key))
        heading('Estado do sistema')
        paragraph('Confira a inicialização segura, o SELinux, o firewall e os arquivos do kit. Na sessão Live, alguns requisitos de instalação ficam pendentes.')
        self.buttons(f,[action('Ver diagnóstico','audit'),action('Consultar atualizações','check')])
        heading('Configurações do KDE e perfis de jogos')
        paragraph('Os pontos locais guardam cinco arquivos do KDE e o perfil do kit. Mantenha seus documentos e uma cópia do sistema em mídia externa. No Live, os pontos se perdem ao desligar.')
        self.buttons(f,[action('Criar ponto','backup'),action('Listar pontos','list'),action('Restaurar ponto','restore')])
        heading('Atualização do Fedora')
        paragraph('Somente no sistema instalado. Revise o backup externo e os pacotes no Konsole. O painel pede confirmação antes de prosseguir.')
        self.buttons(f,[action('Revisar atualização','update'),('Guia de recuperação',lambda:self.open_path(ROOT/'MANUTENCAO.md'))])
    def support_export(self):""")
    replace(gui, "            app.profile.set('fg2-50');", """            assert app.tabs.tab(app.maintenance_frame, 'text') == 'Manutenção'
            app.maintenance_frame.update_idletasks()
            assert len(app.tabs.tabs())==11
            app.profile.set('fg2-50');""")
    replace(kit/"system.sh", "update) ask 'Atualizar Fedora?' && sudo dnf upgrade --refresh;;",
            "update) exec /usr/bin/python3 -B /opt/vaio-gaming-kit/maintenance.py update;;")
    with (kit/"install-files.txt").open("a") as dest:
        for name in ("maintenance.py","recovery.py","MANUTENCAO.md"):
            shutil.copyfile(HERE/name,kit/name)
            dest.write(name+"\n")
    print("RC7_PAYLOAD_SHA256="+manifest(kit),flush=True)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(strict=True))
