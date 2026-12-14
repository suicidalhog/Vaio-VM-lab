#!/usr/bin/env python3
"""Run as disposable Fedora user's normal account against a copied RC5 kit."""
import hashlib,json,os,pathlib,subprocess,sys
P=pathlib.Path
src=P(sys.argv[1]);root=P.home()/".local/share/vaio-gaming"
assert os.geteuid()!=0 and src.resolve()!=root.resolve()
def install():
    r=subprocess.run(["bash",str(src/"setup.sh"),"--profiles-only"],text=True,check=True,capture_output=True)
    print(r.stdout)
    return r.stdout
def snapshot():
    paths=[root/x for x in (src/"install-files.txt").read_text().splitlines()]
    paths += [root/"menu-wrapper",root/"gui-wrapper",P.home()/".local/bin/vaio-control-center",P.home()/".local/bin/vaio-gaming",P.home()/".local/share/applications/vaio-control-center.desktop"]
    return {str(p):[p.stat().st_ino,p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest()] for p in paths}
install();first=snapshot()
backups=root/"backups"
existing=set(backups.iterdir()) if backups.exists() else set()
out=install()
assert "Setup: 0 arquivo(s) gravado(s)" in out
assert snapshot()==first
assert (set(backups.iterdir()) if backups.exists() else set())==existing
# Change one non-executable document in disposable source; verify one write and backup.
p=src/"RESOURCE-LAB.md"
p.write_text(p.read_text()+"\nTest-only fixture change.\n")
old=(root/"RESOURCE-LAB.md").read_bytes()
out=install();assert "Setup: 1 arquivo(s) gravado(s)" in out
after=snapshot()
changed=[k for k in first if first[k]!=after[k]]
assert changed==[str(root/"RESOURCE-LAB.md")]
new=set(backups.iterdir())-existing
assert len(new)==1
assert (next(iter(new))/"RESOURCE-LAB.md").read_bytes()==old
print(json.dumps({"unchanged_reinstall_writes":0,"unchanged_reinstall_new_backups":0,"changed_files":len(changed),"one_file_backup_verified":True}))
