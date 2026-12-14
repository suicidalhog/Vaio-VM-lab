#!/usr/bin/env python3
"""Bounded, read-only resource sampling and comparable idle/load observations."""
import argparse, json, pathlib, statistics, time, shutil, math
P=pathlib.Path
def read(p):
    try:return p.read_text()
    except OSError:return ""
def pairs(p):
    result={}
    for line in read(p).splitlines():
        k,sep,v=line.partition(":")
        if sep:
            try:result[k]=int(v.split()[0])
            except (ValueError,IndexError):pass
    return result
def psi(p):
    result={}
    for line in read(p).splitlines():
        parts=line.split()
        if not parts or parts[0] not in {"some","full"}:continue
        for v in parts[1:]:
            if v.startswith("avg10="):
                try:
                    n=float(v.split("=")[1])
                    if math.isfinite(n) and 0<=n<=100:result[parts[0]]=n
                except ValueError:pass
    return result
def sample(proc=P("/proc"),sys=P("/sys"),root=P("/")):
    m=pairs(proc/"meminfo")
    mib=lambda k:round(m[k]/1024,3) if k in m else None
    cpu=None
    try:
        c=[int(x) for x in read(proc/"stat").splitlines()[0].split()[1:9]]
        if len(c)==8:cpu=[sum(c),c[3]+c[4]]
    except (ValueError,IndexError):pass
    disks={}
    # Kernel diskstats sectors are 512-byte units, even on 4K devices.
    for line in read(proc/"diskstats").splitlines():
        a=line.split()
        if len(a)<14:continue
        name=a[2]
        if not (sys/"block"/name/"device").exists():continue
        try:disks[name]=[int(a[5])*512,int(a[9])*512]
        except ValueError:pass
    g=[]
    for p in (sys/"class/drm").glob("card*/device/gpu_busy_percent"):
        try:
            n=int(read(p))
            if 0<=n<=100:g.append(n)
        except ValueError:pass
    d=shutil.disk_usage(root)
    return {"monotonic_s":time.monotonic(),"cpu_ticks":cpu,"mem_available_mib":mib("MemAvailable"),
            "mem_total_mib":mib("MemTotal"),"swap_used_mib":round((m["SwapTotal"]-m["SwapFree"])/1024,3) if {"SwapTotal","SwapFree"}<=m.keys() else None,
            "root_free_gib":round(d.free/1024**3,3),"root_total_gib":round(d.total/1024**3,3),
            "gpu_busy_pct":max(g) if g else None,"psi_cpu_some_avg10":psi(proc/"pressure/cpu").get("some"),
            "psi_mem_some_avg10":psi(proc/"pressure/memory").get("some"),
            "psi_io_some_avg10":psi(proc/"pressure/io").get("some"),"disk_bytes":disks}
def delta(old,new):
    dt=new["monotonic_s"]-old["monotonic_s"];out={k:v for k,v in new.items() if k not in {"cpu_ticks","disk_bytes","monotonic_s"}}
    out["cpu_busy_pct"]=None
    if old["cpu_ticks"] and new["cpu_ticks"]:
        total=new["cpu_ticks"][0]-old["cpu_ticks"][0];idle=new["cpu_ticks"][1]-old["cpu_ticks"][1]
        if total>0 and 0<=idle<=total:out["cpu_busy_pct"]=100*(total-idle)/total
    out["disk_read_mib_s"]=out["disk_write_mib_s"]=None
    if dt>0 and new["disk_bytes"] and new["disk_bytes"].keys()==old["disk_bytes"].keys():
        diff=[[new["disk_bytes"][k][i]-old["disk_bytes"][k][i] for i in (0,1)] for k in new["disk_bytes"]]
        if all(x>=0 for pair in diff for x in pair):
            for i,k in enumerate(("disk_read_mib_s","disk_write_mib_s")):out[k]=sum(x[i] for x in diff)/dt/1024**2
    return out
def summarize(rows):
    result={}
    for k in sorted(set().union(*(r.keys() for r in rows))):
        v=[r[k] for r in rows if isinstance(r.get(k),(int,float)) and math.isfinite(r[k])]
        if v:result[k]={"median":round(statistics.median(v),3),"min":round(min(v),3),"max":round(max(v),3),"samples":len(v)}
    return result
def compare(a,b):
    keys=("scenario","duration_s","interval_s","host_tag","display","session_type","kernel","workload")
    if any(a.get("conditions",{}).get(k)!=b.get("conditions",{}).get(k) or a.get("conditions",{}).get(k) in (None,"") for k in keys):raise ValueError("Conditions differ or are missing; do not compare")
    if a.get("kind")!="resource_observation" or b.get("kind")!="resource_observation":raise ValueError("Wrong report type")
    if not a.get("complete") or not b.get("complete"):raise ValueError("Incomplete recording")
    return {"kind":"resource_delta","before":a["profile"],"after":b["profile"],"note":"Descriptive single-session differences; repeat 3 times under the same conditions. No causal or game-FPS claim.",
            "median_delta":{k:round(b["metrics"][k]["median"]-v["median"],3) for k,v in a["metrics"].items() if k in b["metrics"]}}
def main():
    import os,platform
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("capture");a.add_argument("--output",type=P,required=True);a.add_argument("--profile",required=True);a.add_argument("--scenario",required=True);a.add_argument("--host-tag",required=True);a.add_argument("--display",required=True);a.add_argument("--workload",required=True);a.add_argument("--seconds",type=int,default=120);a.add_argument("--interval",type=int,default=5)
    c=sub.add_parser("compare");c.add_argument("before",type=P);c.add_argument("after",type=P)
    args=p.parse_args()
    if args.cmd=="compare":
        print(json.dumps(compare(json.loads(args.before.read_text()),json.loads(args.after.read_text())),indent=2));return
    if not 10<=args.seconds<=600 or not 2<=args.interval<=30 or args.seconds%args.interval or args.seconds//args.interval<5:p.error("10–600 s, 2–30 s interval, exact multiple, >=5 intervals")
    rows=[];old=sample();start=time.monotonic();complete=False
    with args.output.open("x",encoding="utf-8") as f:
        try:
            for i in range(1,args.seconds//args.interval+1):
                time.sleep(max(0,start+i*args.interval-time.monotonic()))
                new=sample();rows.append(delta(old,new));old=new
            complete=True
        except KeyboardInterrupt:pass
        result={"kind":"resource_observation","profile":args.profile,"complete":complete,"samples":len(rows),"conditions":{"scenario":args.scenario,"duration_s":args.seconds,"interval_s":args.interval,"host_tag":args.host_tag,"display":args.display,"session_type":os.environ.get("XDG_SESSION_TYPE","unknown"),"kernel":platform.release(),"workload":args.workload},"metrics":summarize(rows),"raw":rows,"note":"Missing sensors stay null; root free space is filesystem capacity, not SSD wear; GPU busy is not FPS."}
        json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(args.output)
    if not complete:raise SystemExit(130)
if __name__=="__main__":main()
