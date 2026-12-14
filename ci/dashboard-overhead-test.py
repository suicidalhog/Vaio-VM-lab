#!/usr/bin/env python3
"""Measure actual dashboard polling in an Xvfb test, not physical GPU load."""
import argparse,importlib,json,sys,time,os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("kit",type=Path);p.add_argument("--revision",choices=["RC4","RC5"],required=True)
p.add_argument("--scenario",choices=["dashboard","other-tab","record-other-tab"],required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args();sys.path.insert(0,str(a.kit.resolve()))
d=importlib.import_module("dashboard")
counts={"sensor_reads":0,"draws":0}
original=d.sample
def sample():
    counts["sensor_reads"]+=1
    return original()
d.sample=sample
app=d.App()
original_draw=app.draw
def draw():
    counts["draws"]+=1
    return original_draw()
app.draw=draw
app.update_idletasks()
if a.scenario!="dashboard":app.tabs.select(1)
if a.scenario=="record-other-tab":app.record=a.output.with_suffix(".csv")
app.update()
# Initial widget layout/configure is outside the timed sampling interval.
counts.update(sensor_reads=0,draws=0)
wall=time.monotonic();cpu=time.process_time()
app.after(12000,app.quit)
app.mainloop()
duration=time.monotonic()-wall
cpu_seconds=time.process_time()-cpu
rss=None
for line in Path("/proc/self/status").read_text().splitlines():
    if line.startswith("VmRSS:"):rss=int(line.split()[1])/1024
report={"revision":a.revision,"scenario":a.scenario,"duration_s":round(duration,3),
        "process_cpu_s":round(cpu_seconds,6),"rss_mib_end":rss,**counts,
        "environment":"Fedora container, Xvfb, synthetic desktop; not physical GPU/VAIO"}
app.destroy()
a.output.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report))
if a.revision=="RC5":
    if a.scenario=="other-tab":assert counts=={"sensor_reads":0,"draws":0}
    if a.scenario=="dashboard":assert counts["sensor_reads"]>=5 and counts["draws"]>=5
    if a.scenario=="record-other-tab":assert counts["sensor_reads"]>=5 and counts["draws"]==0 and a.output.with_suffix(".csv").is_file()
elif a.scenario=="other-tab":assert counts["sensor_reads"]>=5 and counts["draws"]>=5
