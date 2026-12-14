#!/usr/bin/env python3
"""On-demand, bounded, read-only gaming readiness and process diagnostics.
No process termination, cache deletion, tuning, credentials or command-line capture.
"""
import argparse,json,os,pathlib,shutil,stat,time,math
P=pathlib.Path
def read(p,limit=65536):
    try:
        with p.open("r",errors="replace") as f:return f.read(limit)
    except OSError:return ""
def meminfo(proc):
    out={}
    for line in read(proc/"meminfo").splitlines():
        k,_,v=line.partition(":")
        try:out[k]=int(v.split()[0])
        except (ValueError,IndexError):pass
    return out
def process_snapshot(proc,uid,limit=4096):
    items={};scanned=0;truncated=False
    with os.scandir(proc) as entries:
        for ent in entries:
            if not ent.name.isdecimal():continue
            if scanned>=limit:truncated=True;break
            scanned+=1
            p=P(ent.path)
            try:
                if p.stat().st_uid!=uid:continue
                line=read(p/"stat",8192)
                left=line.index("(");right=line.rindex(")")
                name=line[left+1:right];fields=line[right+2:].split()
                pid=int(ent.name)
                start=int(fields[19]);ticks=int(fields[11])+int(fields[12])
                rss=max(0,int(fields[21]))*os.sysconf("SC_PAGE_SIZE")
                # comm only; do not collect argv, environment, files or user name.
                items[(pid,start)]={"pid":pid,"name":name[:80],"cpu_ticks":ticks,"rss_mib":round(rss/1048576,2)}
            except (OSError,ValueError,IndexError):continue
    return items,truncated
def process_delta(before,after,seconds,hz):
    rows=[]
    for key,new in after.items():
        old=before.get(key)
        usage=None
        if old and seconds>0 and hz>0 and new["cpu_ticks"]>=old["cpu_ticks"]:
            usage=round(100*(new["cpu_ticks"]-old["cpu_ticks"])/hz/seconds,2)
        rows.append({k:v for k,v in new.items() if k!="cpu_ticks"}|{"cpu_pct_one_core":usage})
    return {"by_rss":sorted(rows,key=lambda r:r["rss_mib"],reverse=True)[:12],
            "by_cpu":sorted((r for r in rows if r["cpu_pct_one_core"] is not None),key=lambda r:r["cpu_pct_one_core"],reverse=True)[:12],
            "process_count":len(rows),"note":"RSS includes shared pages; do not sum as exclusive RAM. CPU percentage is relative to one logical core. New/reused PIDs have null CPU."}
def storage_scan(base,limit=5000,max_depth=5):
    """Count apparent and allocated bytes in an explicitly selected own directory."""
    base=P(base);seen=set();total=allocated=files=errors=visited=0;truncated=False
    if base.is_symlink() or not base.is_dir():return {"available":False}
    dev=base.stat().st_dev;stack=[(base,0)]
    while stack and not truncated:
        path,depth=stack.pop()
        try:
            with os.scandir(path) as entries:
                for ent in entries:
                    if visited>=limit:truncated=True;break
                    visited+=1
                    try:
                        st=ent.stat(follow_symlinks=False)
                        if st.st_dev!=dev or stat.S_ISLNK(st.st_mode):continue
                        if stat.S_ISDIR(st.st_mode):
                            if depth<max_depth:stack.append((P(ent.path),depth+1))
                            else:truncated=True;break
                        elif stat.S_ISREG(st.st_mode):
                            key=(st.st_dev,st.st_ino)
                            if key in seen:continue
                            seen.add(key);total+=st.st_size;allocated+=st.st_blocks*512;files+=1
                    except OSError:errors+=1
        except OSError:errors+=1
    return {"available":True,"files":files,"apparent_mib":round(total/1048576,2),
            "allocated_mib":round(allocated/1048576,2),"visited":visited,"errors":errors,"partial":truncated or errors>0,
            "note":"Allocated bytes can include shared extents; no promised reclaimable space."}
def recommendations(m,free_gib,total_gib,tools,mode):
    result=[]
    available=m.get("MemAvailable");total=m.get("MemTotal")
    if available is not None and total and (available<2048*1024 or available/total<.12):
        result.append({"level":"warning","code":"memory-headroom","text":"Pouca RAM disponível. Revise os processos listados e feche aplicativos manualmente antes de iniciar o jogo."})
    if total_gib and (free_gib<15 or free_gib/total_gib<.08):
        result.append({"level":"warning","code":"disk-headroom","text":"Espaço livre baixo. Revise arquivos grandes e bibliotecas pelo gerenciador de armazenamento; não apague shaders automaticamente."})
    if mode=="local":
        if not tools.get("steam"):result.append({"level":"info","code":"steam-cli","text":"Steam não encontrado no PATH; verifique também a instalação Flatpak."})
        if not tools.get("vulkaninfo"):result.append({"level":"info","code":"vulkan-tool","text":"Ferramenta Vulkan ausente; isso não prova falha de driver."})
        if not tools.get("gamescope"):result.append({"level":"info","code":"gamescope","text":"Gamescope opcional ausente; use primeiro o perfil básico."})
    if mode=="cloud":
        result.append({"level":"info","code":"cloud-separate","text":"GeForce NOW: avaliar latência, perda e decodificação no cliente. FPS remoto não mede GPU local."})
    if not result:result.append({"level":"info","code":"no-obvious-headroom-warning","text":"Nenhum alerta heurístico de RAM/espaço; isso não certifica estabilidade ou FPS."})
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["local","cloud"],default="local");p.add_argument("--output",type=P);p.add_argument("--seconds",type=int,default=2,choices=[2,3,5]);p.add_argument("--storage",action="store_true",help="bounded own kit logs/backups inventory")
    a=p.parse_args()
    if os.geteuid()==0:p.error("Run as ordinary user")
    proc=P("/proc");before,t0=process_snapshot(proc,os.getuid());start=time.monotonic();time.sleep(a.seconds);after,t1=process_snapshot(proc,os.getuid());dt=time.monotonic()-start
    m=meminfo(proc);d=shutil.disk_usage("/")
    tools={x:bool(shutil.which(x)) for x in ("steam","flatpak","gamescope","gamemoderun","mangohud","vulkaninfo","lsfg-vk")}
    free=d.free/1024**3;total=d.total/1024**3
    report={"schema":1,"mode":a.mode,"read_only":True,"mem_available_mib":round(m["MemAvailable"]/1024,2) if "MemAvailable" in m else None,
            "mem_total_mib":round(m["MemTotal"]/1024,2) if "MemTotal" in m else None,"root_free_gib":round(free,2),"root_total_gib":round(total,2),
            "commands_present":tools,"processes":process_delta(before,after,dt,os.sysconf("SC_CLK_TCK")),
            "process_scan_partial":t0 or t1,"recommendations":recommendations(m,free,total,tools,a.mode)}
    if a.storage:
        root=P.home()/".local/share/vaio-gaming"
        report["kit_storage"]={name:storage_scan(root/name) for name in ("logs","backups")} if not root.is_symlink() else {}
    encoded=json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)
    if a.output:
        with a.output.open("x",encoding="utf-8") as f:f.write(encoded+"\n")
    print(encoded)
if __name__=="__main__":main()
