#!/usr/bin/env python3
"""Check module alias declarations in the exact RC6 filesystem.
Static matching is not physical binding, firmware initialization or device function.
"""
import argparse,fnmatch,json,pathlib,re
P=pathlib.Path
DEVICES=[
    ("AMD Radeon integrated","pci:v00001002d000015E7sv00002782sd00001100bc03sc00i00","amdgpu"),
    ("Realtek Ethernet","pci:v000010ECd00008168sv000010ECsd00000123bc02sc00i00","r8169"),
    ("Realtek Wi-Fi","pci:v000010ECd0000B852sv000010ECsd0000B852bc02sc80i00","rtw89_8852be"),
    ("Kingston NVMe","pci:v00002646d00005017sv00002646sd00005017bc01sc08i02","nvme"),
    ("Realtek Bluetooth","usb:v0BDApB85Bd0000dc00dsc00dp00icE0isc01ip01in00","btusb"),
]
def audit(text,builtin=b""):
    aliases=[]
    for line in text.splitlines():
        fields=line.split()
        if len(fields)==3 and fields[0]=="alias":aliases.append((fields[1],fields[2]))
    for field in builtin.split(b"\0"):
        m=re.fullmatch(rb"([A-Za-z0-9_-]+)\.alias=(.+)",field)
        if m:aliases.append((m[2].decode(errors="replace"),m[1].decode().replace("-","_")))
    result=[]
    for name,modalias,expected in DEVICES:
        matches=sorted({m for pattern,m in aliases if fnmatch.fnmatchcase(modalias,pattern)})
        result.append({"device":name,"modalias":modalias,"expected_module":expected,"matches":matches,"declared_match":expected in matches})
    return {"scope":"static kernel module aliases; no physical devices tested","devices":result,"passed":all(x["declared_match"] for x in result)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("aliases",type=P);p.add_argument("--output",type=P,required=True);p.add_argument("--builtin",type=P);a=p.parse_args()
    r=audit(a.aliases.read_text(errors="replace"),a.builtin.read_bytes() if a.builtin else b"");a.output.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
    raise SystemExit(0 if r["passed"] else 1)
