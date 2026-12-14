#!/usr/bin/env python3
"""RC5 resource improvements layered over RC4; no automatic system changes."""
import pathlib,shutil,subprocess,sys
kit,ci,docs=[pathlib.Path(x).resolve() for x in sys.argv[1:]]
subprocess.run([sys.executable,str(ci/"prepare-rc4.py"),str(kit),str(ci),str(docs)],check=True)
subprocess.run([sys.executable,str(ci/"patch-setup-idempotent.py"),str(kit)],check=True)
subprocess.run(["bash","-n",str(kit/"setup.sh")],check=True)
p=kit/"dashboard.py";s=p.read_text()
def change(old,new):
    global s
    if s.count(old)!=1:raise ValueError("Expected one anchor: "+old[:100])
    s=s.replace(old,new,1)
change("v6.0 RC4","v6.0 RC5")
change("Manual RC4","Manual RC5")
change("self.cloud_tab();self.after(200,self.tick)","self.cloud_tab();self.resource_tab();self.after(200,self.tick)")
change("from dashboard_core import PROFILES","from telemetry_policy import poll_policy\nfrom dashboard_core import PROFILES")
change("    def tick(self):\n        try:","""    def tick(self):
        try:
            active=self.state()=='normal' and self.tabs.index(self.tabs.select())==0
            delay,collect,draw=poll_policy(active,self.state()=='normal',bool(self.record))
            if not collect:
                self.prev=None
                self.after(delay,self.tick);return""")
change("            self.draw()\n        except Exception as e:self.status.set('Telemetria indisponível: '+str(e));self.record=None\n        self.after(2000,self.tick)","""            if draw:self.draw()
        except Exception as e:self.status.set('Telemetria indisponível: '+str(e));self.record=None
        self.after(locals().get('delay',2000),self.tick)""")
change("    def support_export(self):","""    def resource_tab(self):
        f=self.tab('Recursos');ttk.Label(f,text='Perfil leve • diagnóstico e comparação',font=('Sans',14,'bold')).pack(anchor='w')
        ttk.Label(f,text='Mantém o estilo macOS e Breeze. Reduz blur/contraste do KWin opcionalmente, sem desativar compositor, drivers ou segurança. A coleta do painel pausa em abas inativas e quando minimizado, exceto durante gravação.',wraplength=790).pack(anchor='w',pady=10)
        self.buttons(f,[('Ver efeitos',lambda:self.terminal('visual-lite.py','status')),('Aplicar visual leve',lambda:self.terminal('visual-lite.py','apply')),('Restaurar efeitos',lambda:self.terminal('visual-lite.py','restore'))])
        ttk.Label(f,text='Auditoria de RAM, CPU, GPU, pressão de memória/I/O, swap e tráfego de disco. Faça três capturas por condição; não confunda uso de GPU com FPS.',wraplength=790,foreground=MUTED).pack(anchor='w',pady=10)
        self.buttons(f,[('Capturar recursos',self.capture_resources),('Comparar duas capturas',self.compare_resources),('Guia de otimização',lambda:self.open_path(ROOT/'RESOURCE-LAB.md'))])
    def capture_resources(self):
        from tkinter import simpledialog
        values=[]
        for prompt,default in [('Perfil (ex.: baseline/leve)','baseline'),('Cenário (ex.: idle/mapa)','idle'),('Identificador anônimo do PC','vaio'),('Resolução / Hz','2560x1440-60'),('Carga (ex.: desktop sem apps)','desktop')]:
            v=simpledialog.askstring('Captura 120 s',prompt,initialvalue=default,parent=self)
            if not v or not v.strip():return
            values.append(v.strip())
        out=filedialog.asksaveasfilename(defaultextension='.json',initialfile='resource-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
        if out:self.terminal('resource-lab.py','capture','--profile',values[0],'--scenario',values[1],'--host-tag',values[2],'--display',values[3],'--workload',values[4],'--output',out)
    def compare_resources(self):
        a=filedialog.askopenfilename(title='Captura anterior',filetypes=[('JSON','*.json')])
        if not a:return
        b=filedialog.askopenfilename(title='Captura posterior',filetypes=[('JSON','*.json')])
        if b:self.terminal('resource-lab.py','compare',a,b)
    def support_export(self):""")
p.write_text(s)
for name in ("resource-lab.py","visual-lite.py","telemetry_policy.py"):
    shutil.copy2(ci/name,kit/name)
shutil.copy2(docs/"RESOURCE-LAB.md",kit/"RESOURCE-LAB.md")
with (kit/"install-files.txt").open("a") as f:f.write("resource-lab.py\nvisual-lite.py\ntelemetry_policy.py\nRESOURCE-LAB.md\n")
subprocess.run([sys.executable,"-m","py_compile",str(p)],check=True)
print("RC5 resource integration prepared")
