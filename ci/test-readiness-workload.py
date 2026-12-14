#!/usr/bin/env python3
"""Controlled ordinary-user process ranking test, bounded CPU/RAM/time."""
import json,os,subprocess,sys,time,tempfile
from pathlib import Path
assert os.geteuid()!=0
tool=Path(sys.argv[1]).resolve(strict=True)
out=Path(sys.argv[2])
# Spawn only these three disposable workloads. No unrelated process is touched.
worker="""import ctypes,sys,time
name,mode=sys.argv[1:]
assert ctypes.CDLL(None).prctl(15,name.encode(),0,0,0)==0
if mode=='ram':
    x=bytearray(96*1024*1024)
    for i in range(0,len(x),4096):x[i]=1
print('READY',flush=True)
end=time.monotonic()+20
if mode=='cpu':
    n=0
    while time.monotonic()<end:n=(n*7+1)%1000003
else:time.sleep(20)
"""
workers=[]
try:
    for name,mode in [("vaioqa-cpu","cpu"),("vaioqa-ram","ram"),("vaioqa-idle","idle")]:
        p=subprocess.Popen([sys.executable,"-u","-c",worker,name,mode],stdout=subprocess.PIPE,text=True)
        workers.append(p)
        # readline has bounded worker life; no arbitrary external process.
        assert p.stdout.readline().strip()=="READY"
    with tempfile.TemporaryDirectory() as t:
        report=Path(t)/"sample.json"
        subprocess.run([sys.executable,str(tool),"--mode","local","--seconds","3","--output",str(report)],check=True,timeout=12,stdout=subprocess.DEVNULL)
        raw=json.loads(report.read_text())
    rss={r["pid"]:r for r in raw["processes"]["by_rss"]}
    cpu={r["pid"]:r for r in raw["processes"]["by_cpu"]}
    a,b,c=[p.pid for p in workers]
    assert all(pid in rss and pid in cpu for pid in (a,b,c))
    assert rss[b]["rss_mib"]>=90 and rss[b]["rss_mib"]-rss[c]["rss_mib"]>=80
    assert cpu[a]["cpu_pct_one_core"]>=25 and cpu[a]["cpu_pct_one_core"]>cpu[c]["cpu_pct_one_core"]+20
    assert cpu[b]["cpu_pct_one_core"]<=10 and cpu[c]["cpu_pct_one_core"]<=10
    result={"passed":True,"workload":"three controlled ordinary-user child processes","process_count":raw["processes"]["process_count"],"cpu_worker":cpu[a],"memory_worker":rss[b],"idle_worker":cpu[c],"not_physical_benchmark":True}
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
finally:
    for p in workers:
        if p.poll() is None:p.terminate()
    for p in workers:
        try:p.wait(timeout=3)
        except subprocess.TimeoutExpired:p.kill();p.wait()
