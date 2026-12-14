#!/usr/bin/env python3
"""Opt-in low-effect KDE profile. Per-key rollback, no root, no services disabled."""
import argparse,contextlib,fcntl,json,os,pathlib,shutil,subprocess,tempfile
P=pathlib.Path
KEYS=(("kwinrc","Plugins","blurEnabled","false"),("kwinrc","Plugins","contrastEnabled","false"))
def ident(key):return "/".join(key[:3])
def atomic(path,data):
    fd,name=tempfile.mkstemp(prefix=".visual-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)
class KDE:
    def __init__(self):
        if os.geteuid()==0 or "KDE" not in os.environ.get("XDG_CURRENT_DESKTOP",""):raise RuntimeError("Run as ordinary KDE desktop user")
        self.conf=P(os.environ.get("XDG_CONFIG_HOME",P.home()/".config"))
        if not self.conf.is_absolute():raise RuntimeError("Config path must be absolute")
        self.qdb=next((p for x in ("qdbus6","qdbus-qt6","/usr/lib64/qt6/bin/qdbus","qdbus") if (p:=shutil.which(x))),None)
        if not self.qdb or not shutil.which("kreadconfig6") or not shutil.which("kwriteconfig6"):raise RuntimeError("KDE config tools unavailable")
    def args(self,key):
        file,group,k,_=key
        p=self.conf/file
        if p.is_symlink():raise RuntimeError("Refusing symlink config file")
        return ["--file",str(p),"--group",group,"--key",k]
    def read(self,key):
        missing="__VAIO_MISSING_6F93__"
        v=subprocess.check_output(["kreadconfig6",*self.args(key),"--default",missing],text=True,timeout=10).rstrip("\n")
        if v==missing:return None
        if v not in {"true","false"}:raise RuntimeError("Unexpected setting value: "+ident(key))
        return v
    def write(self,key,value):
        subprocess.run(["kwriteconfig6",*self.args(key),*(["--delete"] if value is None else [value])],check=True,timeout=10)
        if self.read(key)!=value:raise RuntimeError("Write verification failed: "+ident(key))
    def reload(self):
        subprocess.run([self.qdb,"org.kde.KWin","/KWin","reconfigure"],check=True,timeout=10)
def restore(kde,journal,record):
    # Validate all keys first. Refuse conflicting manual edits rather than overwrite.
    for k in KEYS:
        name=ident(k)
        if kde.read(k) not in (record["before"][name],k[3]):
            raise RuntimeError("Manual change detected: "+name+"; backup retained")
    for k in KEYS:
        kde.write(k,record["before"][ident(k)])
    kde.reload()
    journal.unlink()
def apply(kde,journal):
    if journal.exists():raise RuntimeError("Profile/backup already exists. Restore first.")
    before={ident(k):kde.read(k) for k in KEYS}
    record={"schema":1,"before":before,"profile":"light-effects"}
    atomic(journal,record)
    try:
        for k in KEYS:kde.write(k,k[3])
        kde.reload()
    except Exception:
        try:restore(kde,journal,record)
        except Exception as e:print("Rollback pending; backup retained:",e)
        raise
def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=["status","apply","restore"]);p.add_argument("--yes",action="store_true");a=p.parse_args()
    kde=KDE()
    state=P(os.environ.get("XDG_STATE_HOME",P.home()/".local/state"))/"vaio-gaming"
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    if state.is_symlink():raise RuntimeError("Refusing symlink state")
    journal=state/"light-effects.json"
    with (state/"light-effects.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if journal.is_symlink():raise RuntimeError("Refusing symlink backup")
        if a.action=="status":
            print(json.dumps({"settings":{ident(k):kde.read(k) for k in KEYS},"restore_available":journal.exists(),"note":"Configured values, not measured GPU load."},indent=2));return
        if not a.yes and input("Alterar apenas efeitos de blur/contraste do KDE? [s/N] ").lower()!="s":return
        if a.action=="apply":apply(kde,journal)
        else:
            if not journal.exists():raise RuntimeError("No active backup")
            record=json.loads(journal.read_text())
            if record.get("schema")!=1 or set(record.get("before",{}))!={ident(k) for k in KEYS} or any(v not in (None,"true","false") for v in record["before"].values()):raise RuntimeError("Invalid backup")
            restore(kde,journal,record)
        print("OK. Layout, Breeze, compositor, drivers and security preserved.")
if __name__=="__main__":main()
