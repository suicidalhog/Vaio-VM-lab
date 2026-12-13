#!/usr/bin/env python3
"""Accessibility-driven Anaconda guided install, disposable CI guest ONLY.

No physical disk access, no arbitrary coordinate clicks. Fails closed on unknown
controls, ambiguous labels, unexpected review or missing completion evidence.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path
import pyatspi

def text(v): return " ".join((v or "").split())
def nodes(root,limit=10000):
    stack=[root]; count=0
    while stack:
        obj=stack.pop();count+=1
        if count>limit:raise RuntimeError("Accessibility tree limit exceeded")
        yield obj
        try:
            stack.extend(obj.getChildAtIndex(i) for i in reversed(range(obj.childCount)))
        except Exception:pass

def visible(obj):
    try:
        st=obj.getState()
        return st.contains(pyatspi.STATE_SHOWING) and st.contains(pyatspi.STATE_VISIBLE)
    except Exception:return False

def label(obj):
    try:return text(obj.name)
    except Exception:return ""

def role(obj):
    try:return obj.getRoleName()
    except Exception:return ""

def tree():
    desktop=pyatspi.Registry.getDesktop(0)
    for app in desktop:
        items=[n for n in nodes(app) if visible(n)]
        names=[label(n) for n in items]
        # Identify actual installer by product title AND wizard labels; do not
        # drive terminals, Welcome Center, browser chrome or other applications.
        if any("Fedora Linux" in x and "installation" in x.lower() for x in names) and any(x=="Review and install" for x in names):
            return items
    raise RuntimeError("Anaconda accessibility tree not identified")

def snapshot(items,stage):
    data=[{"role":role(n),"name":label(n)} for n in items if label(n)]
    print("VAIO_A11Y_SNAPSHOT "+json.dumps({"stage":stage,"nodes":data},ensure_ascii=True),flush=True)
    return data

def click(items,names,roles):
    choices=[n for n in items if label(n) in names and role(n) in roles and n.getState().contains(pyatspi.STATE_SENSITIVE)]
    if len(choices)!=1:raise RuntimeError("Expected one enabled control "+str(names)+", got "+str(len(choices)))
    obj=choices[0];a=obj.queryAction()
    actions=[i for i in range(a.nActions) if a.getName(i).lower() in {"click","press","activate","toggle"}]
    if len(actions)!=1:raise RuntimeError("No unique accessible activation")
    print("VAIO_A11Y_ACTION "+label(obj),flush=True)
    if not a.doAction(actions[0]):raise RuntimeError("Accessibility action failed")

def guard():
    assert os.geteuid()!=0 and Path("/sys/class/dmi/id/product_name").read_text().strip()=="VAIO-INSTALL-CI"
    assert subprocess.check_output(["systemd-detect-virt"],text=True).strip() in {"kvm","qemu"}
    assert subprocess.check_output(["findmnt","-n","-o","FSTYPE","/"],text=True).strip()=="overlay"
    raw=json.loads(subprocess.check_output(["lsblk","-b","-J","-o","NAME,TYPE,SIZE,RO"],text=True))
    disks=[x for x in raw["blockdevices"] if x["type"]=="disk" and not (x["name"].startswith("zram") and Path("/sys/class/block",x["name"],"comp_algorithm").is_file())]
    assert len(disks)==1 and disks[0]["name"]=="vda" and int(disks[0]["size"])==64*1024**3 and not disks[0]["ro"]
    assert not disks[0].get("children"),"Target must be empty before installation"

def wait_tree(timeout=80):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:return tree()
        except RuntimeError:time.sleep(2)
    raise RuntimeError("Installer tree unavailable")

def main():
    guard()
    assert sys.argv[1:] in (["--review-only"],["--install-isolated-qcow2"])
    commit=sys.argv[1]=="--install-isolated-qcow2"
    buttons={"push button","button"}
    items=wait_tree();data=snapshot(items,"welcome")
    if not any("Welcome" in x["name"] for x in data):raise RuntimeError("Expected welcome page")
    click(items,{"Next"},buttons)
    time.sleep(5)
    items=wait_tree();data=snapshot(items,"method")
    if not any(x["name"]=="Destination" for x in data):raise RuntimeError("Missing destination")
    radio=[n for n in items if label(n)=="Use entire disk" and role(n)=="radio button"]
    if len(radio)!=1:raise RuntimeError("No unique guided empty-disk scenario")
    if not radio[0].getState().contains(pyatspi.STATE_CHECKED):
        click(items,{"Use entire disk"},{"radio button"})
    time.sleep(3)
    click(wait_tree(),{"Next"},buttons)
    time.sleep(5)
    items=wait_tree();data=snapshot(items,"storage")
    # No encryption/account setup automation; only advance known storage page.
    if not any(x["name"]=="Storage configuration" for x in data):raise RuntimeError("Unexpected storage page")
    if not any(x["name"]=="Next" and x["role"] in buttons for x in data):raise RuntimeError("Storage page not ready")
    click(items,{"Next"},buttons)
    time.sleep(5)
    items=wait_tree();data=snapshot(items,"review")
    names=[x["name"] for x in data]
    if "Review and install" not in names or not any(re.search(r"\bvda\b|QEMU HARDDISK",n,re.I) for n in names):
        raise RuntimeError("Review does not explicitly identify virtual target")
    guard() # re-check empty target immediately before authorizing writes
    print("VAIO_INSTALL_REVIEW_PASS",flush=True)
    if not commit:return
    # Accept only actual installer confirmation checkbox and action. Unknown
    # wording is a blocker rather than guessing. Only disposable vda is present.
    check=[n for n in items if role(n)=="check box" and re.search(r"data|disk|confirm|understand",label(n),re.I)]
    if len(check)!=1:raise RuntimeError("Expected unique review confirmation checkbox")
    if not check[0].getState().contains(pyatspi.STATE_CHECKED):click(items,{label(check[0])},{"check box"})
    time.sleep(2)
    click(wait_tree(),{"Erase data and install","Install"},buttons)
    print("VAIO_INSTALL_COMMIT_CLICKED",flush=True)
    deadline=time.monotonic()+1200
    while time.monotonic()<deadline:
        time.sleep(8)
        try:items=wait_tree(10)
        except RuntimeError:continue
        data=snapshot(items,"progress")
        names=[x["name"] for x in data]
        if any("Installation failed" in n for n in names):raise RuntimeError("Anaconda failed")
        if any(n in {"Installation complete","Installation completed","Installation successful"} for n in names) and "Reboot" in names:
            print("VAIO_INSTALL_GUI_COMPLETE",flush=True);return
    raise RuntimeError("Installation completion not observed")

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("VAIO_INSTALL_A11Y_FAIL "+repr(e),flush=True)
        raise
