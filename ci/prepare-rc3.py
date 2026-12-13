#!/usr/bin/env python3
"""RC3 overlay for the exact verified RC2 source, with safe defaults."""
import pathlib, sys, shutil, hashlib
kit, ci, docs = [pathlib.Path(x).resolve() for x in sys.argv[1:]]
def change(name, replacements):
    p=kit/name
    s=p.read_text()
    for old,new in replacements:
        if s.count(old)!=1:
            raise SystemExit(f"{name}: expected exactly one patch anchor: {old[:80]}")
        s=s.replace(old,new,1)
    p.write_text(s)
change("launch.sh",[
    ('for c in mangohud; do command -v "$c" >/dev/null || { echo "$c ausente"; exit 1; }; done',
     '''hud=$\{VAIO_ENABLE_MANGOHUD:-0\}
case "$hud" in 0|1) ;; *) echo "VAIO_ENABLE_MANGOHUD deve ser 0 ou 1"; exit 2;; esac
if [[ $hud == 1 ]]; then
  command -v mangohud >/dev/null || { echo "MangoHud ausente"; exit 1; }
  ver=$(rpm -q --qf '%{VERSION}' mangohud 2>/dev/null) || { echo "Use um RPM Fedora de MangoHud validado"; exit 1; }
  case "$ver" in 0.8.3~rc1|0.8.3-rc1|0.8.3rc1) echo "MangoHud RC1 afetado: logging bloqueado. Atualize e qualifique o pacote."; exit 2;; esac
  unset DISABLE_MANGOHUD
else
  unset MANGOHUD MANGOHUD_CONFIG MANGOHUD_CONFIGFILE
  export DISABLE_MANGOHUD=1
  if [[ $\{LD_PRELOAD:-\} == *MangoHud* || $\{LD_PRELOAD:-\} == *mangohud* ]]; then echo "Remova o preload global MangoHud antes do smoke test"; exit 2; fi
fi'''.replace("\\{","{").replace("\\}","}")),
    ('export MANGOHUD_CONFIGFILE="$session/hud.conf"','if [[ $hud == 1 ]]; then export MANGOHUD_CONFIGFILE="$session/hud.conf"; fi\nprintf "hud_enabled=%s\\n" "$hud" >> "$session/session.txt"'),
    ('cmd=(mangohud "$@")','cmd=("$@")\nif [[ $hud == 1 ]]; then cmd=(mangohud "$@"); fi')
])
change("dashboard.py",[
    ('v6.0 RC2','v6.0 RC3'),
    ('self.hardware();self.acceptance_tab();self.after','self.hardware();self.acceptance_tab();self.cloud_tab();self.after'),
    ('    def support_export(self):','''    def cloud_tab(self):
        f=self.tab('Cloud Gaming');ttk.Label(f,text='GeForce NOW • análise separada do hardware local',font=('Sans',14,'bold')).pack(anchor='w')
        ttk.Label(f,text='Use apenas métricas realmente exibidas pelo serviço. FPS do stream não é FPS da Vega 8. Login e MFA apenas no serviço oficial.',wraplength=780).pack(anchor='w',pady=12)
        self.buttons(f,[('Abrir GeForce NOW',lambda:self.spawn('xdg-open','https://play.geforcenow.com/')),('Protocolo cloud',lambda:self.open_path(ROOT/'poe-cloud-lab.md')),('Criar CSV',self.cloud_template),('Analisar CSV',self.cloud_analyze)])
        ttk.Label(f,text='Três sessões de pelo menos 120 s, cinco amostras por sessão, com condições equivalentes. Campos desconhecidos ficam vazios.',wraplength=780,foreground=MUTED).pack(anchor='w',pady=12)
    def cloud_template(self):
        p=filedialog.asksaveasfilename(defaultextension='.csv',initialfile='cloud-observations.csv')
        if p:self.terminal('cloud-benchmark.py','--template',p)
    def cloud_analyze(self):
        p=filedialog.askopenfilename(filetypes=[('CSV','*.csv')])
        if not p:return
        out=filedialog.asksaveasfilename(defaultextension='.json',initialfile='cloud-report.json')
        if out:self.terminal('cloud-benchmark.py',p,'--output',out)
    def physical_collect(self):
        phase=messagebox.askyesnocancel('Fase do teste','O sistema foi instalado em disco? Sim = instalado; Não = Live; Cancelar = sair.')
        if phase is None:return
        parent=filedialog.askdirectory()
        if parent:
            name='evidence-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
            self.terminal('physical-qa.py','--phase','installed' if phase else 'live','--output',str(pathlib.Path(parent)/name))
    def support_export(self):'''),
    ("('Guia de validação',lambda:self.open_path(ROOT/'ACEITACAO.md'))","('Guia de validação',lambda:self.open_path(ROOT/'ACEITACAO.md'))]);self.buttons(f,[('Diagnóstico físico',self.physical_collect),('Manual RC3',lambda:self.open_path(ROOT/'physical-test.md'))"),
    ("('Copiar comando gerenciado',self.copy_session)","('Copiar comando gerenciado',self.copy_session),('Copiar benchmark opt-in',self.copy_benchmark)"),
    ('    def copy_session(self):','''    def copy_benchmark(self):
        if self.managed_cmd.get() and messagebox.askyesno('Benchmark opcional','Use somente após validar uma versão corrigida do RPM MangoHud. RC1 é bloqueada. Continuar?'):
            self.clipboard_clear();self.clipboard_append('VAIO_ENABLE_MANGOHUD=1 '+self.managed_cmd.get());self.status.set('Benchmark opt-in copiado.')
    def copy_session(self):'''),
    ('Para benchmarks elegíveis, copie pela aba Sessões.','Por padrão, os comandos são smoke tests sem MangoHud. Para benchmark, use o botão opt-in na aba Sessões após qualificar o RPM.'),
    ('Três execuções gerenciadas de 120 s por perfil • Shift esquerdo + F2 • fechar jogo normalmente','Benchmark opt-in: qualifique o MangoHud primeiro. Três execuções gerenciadas de 120 s por perfil • Shift esquerdo + F2'),
    ('Use a aba Sessões para benchmarks elegíveis.','Use o botão benchmark opt-in apenas com RPM MangoHud corrigido. O comando comum não grava FPS.')
])
change("benchmark-plan.sh",[
    ("printf '%-12s python3","printf '%-12s VAIO_ENABLE_MANGOHUD=1 python3"),
    ("printf '\\nAquecimento 5 min;","printf '\\nQualifique o RPM MangoHud primeiro; a versão RC1 é bloqueada. Aquecimento 5 min;")
])
# Include all companion files in the existing install manifest.
names=[]
for base,name in [(ci,"physical-qa.py"),(ci,"cloud-benchmark.py"),(ci,"verify-installed.sh"),(docs,"poe-cloud-lab.md"),(docs,"physical-test.md")]:
    if (kit/name).exists():raise SystemExit("Unexpected existing file "+name)
    shutil.copy2(base/name,kit/name)
    names.append(name)
with (kit/"install-files.txt").open("a") as f:
    f.write("".join(name+"\n" for name in names))
(kit/"RC3-NOTICE.md").write_text("RC3: smoke tests default to no MangoHud. Logging requires explicit opt-in and rejects the known affected RPM. Cloud and hardware diagnostics are integrated. Source-fixed MangoHud is not a production RPM. No physical hardware or installed-disk guarantee.\n")
with (kit/"install-files.txt").open("a") as f:f.write("RC3-NOTICE.md\n")
print("RC3 patch applied; original RC2 archive unchanged.")
