"""Use a disposable Fedora home. Real Tk buttons, stub only the external launches."""
from pathlib import Path
import os
import subprocess
import sys
from tkinter import ttk
from unittest.mock import patch

root=Path.home()/".local/share/vaio-gaming"
kit=Path("/opt/vaio-gaming-kit")
if os.getuid()==0 or not Path("/.dockerenv").exists() or Path.home()!=Path("/home/vaioqa"):
    raise SystemExit("Use an unprivileged disposable Fedora container")
sys.path.insert(0,str(root))
import dashboard
import maintenance


def buttons(parent):
    for w in parent.winfo_children():
        if isinstance(w,ttk.Button):
            yield w
        yield from buttons(w)


app=dashboard.App()
errors=[]
app.report_callback_exception=lambda e,v,t:errors.append(e.__name__)
try:
    app.update()
    assert len(app.tabs.tabs())==11
    # Test the link from Sistema, not just programmatic selection of the last tab.
    shortcut,=[b for b in buttons(app.tabs) if b.cget("text")=="Manutenção"]
    shortcut.invoke()
    app.update()
    assert app.tabs.select()==str(app.maintenance_frame)
    commands=[]
    with patch.object(dashboard.shutil,"which",return_value="/usr/bin/konsole"),patch.object(
            dashboard.subprocess,"Popen") as popen:
        popen.return_value.poll.return_value=0
        for b in buttons(app.maintenance_frame):
            assert b.winfo_ismapped() and b.winfo_rootx()+b.winfo_width()<=app.winfo_rootx()+app.winfo_width()
            assert b.winfo_rooty()+b.winfo_height()<=app.winfo_rooty()+app.winfo_height()
            b.invoke()
            args=popen.call_args.args[0]
            if b.cget("text")=="Guia de recuperação":
                assert args[-1]==str(root/"MANUTENCAO.md") and (root/"MANUTENCAO.md").is_file()
                continue
            assert args[:-1]==["/usr/bin/konsole","--separate","--hold","-e","python3",str(kit/"maintenance.py")]
            commands.append(args[-1])
        assert not errors and sorted(commands)==["audit","backup","check","list","restore","update"]
    print("11 tabs, Sistema link, 6 command bindings and guide passed.")
finally:
    app.destroy()

assert maintenance.payload(kit)
def run(cmd,text=None):
    return subprocess.run(["python3","-B",str(kit/"maintenance.py"),cmd],input=text,
                          capture_output=True,text=True,timeout=40)

audit=run("audit")
assert audit.returncode==1 and '"kit_rc7_em_opt": true' in audit.stdout
assert run("update").returncode==2
profile=root/"profiles.toml"
initial=profile.read_bytes()
saved=run("backup")
assert saved.returncode==0,saved.stderr
key=saved.stdout.strip().split()[-1]
assert len(key)==64 and key[:12] in run("list").stdout
profile.write_bytes(initial+b"\n# test\n")
assert run("restore",key[:12]+"\nCANCELAR\n").returncode==0
assert profile.read_bytes()!=initial
confirmed=run("restore",key[:12]+"\nRESTAURAR\n")
assert confirmed.returncode==0 and profile.read_bytes()==initial
assert "íntegro" in run("list").stdout
print("Verified kit, blocked container upgrade, checkpoint, cancel and restore passed.")
