#!/usr/bin/env python3
"""Next resource revision: retain the ten-tab RC5 interface and add on-demand readiness."""
import pathlib,shutil,subprocess,sys
kit,ci,docs=[pathlib.Path(x).resolve() for x in sys.argv[1:]]
subprocess.run([sys.executable,str(ci/"prepare-rc5.py"),str(kit),str(ci),str(docs)],check=True)
p=kit/"dashboard.py";s=p.read_text()
def change(old,new):
    global s
    if s.count(old)!=1:raise ValueError("Missing unique integration anchor "+old[:80])
    s=s.replace(old,new,1)
change("v6.0 RC5","v6.0 RC6")
change("Manual RC5","Manual RC6")
change("    def capture_resources(self):","""        ttk.Label(f,text='Preflight de jogos • processos e armazenamento',font=('Sans',12,'bold')).pack(anchor='w',pady=(12,3))
        self.buttons(f,[('Jogo local',lambda:self.readiness('local')),('GeForce NOW',lambda:self.readiness('cloud')),('Inventário do kit',lambda:self.readiness('local',True))])
    def readiness(self,mode,storage=False):
        out=filedialog.asksaveasfilename(defaultextension='.json',initialfile='readiness-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
        if out:
            args=['gaming-readiness.py','--mode',mode,'--output',out]
            if storage:args.append('--storage')
            self.terminal(*args)
    def capture_resources(self):""")
p.write_text(s)
shutil.copy2(ci/"gaming-readiness.py",kit/"gaming-readiness.py")
shutil.copy2(docs/"GAMING-READINESS.md",kit/"GAMING-READINESS.md")
with (kit/"install-files.txt").open("a") as f:f.write("gaming-readiness.py\nGAMING-READINESS.md\n")
subprocess.run([sys.executable,"-m","py_compile",str(p),str(kit/"gaming-readiness.py")],check=True)
print("RC6 readiness integration prepared; no autostart services")
