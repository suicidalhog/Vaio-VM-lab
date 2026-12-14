#!/usr/bin/env python3
"""Recognize only the known RC5 Plasma language page, using actual CI screenshot.

This is a narrowly scoped fail-closed navigation guard, not OCR, login proof,
or a general GUI driver. No credentials or disk modification.
"""
import argparse,hashlib,json,pathlib
P=pathlib.Path
REFERENCE_SHA="66dad2600ed2d9e5f1944ce8e0e6c705a7c1913b04b61b0283562533f00afabb"
FOCUS_SHA="56a65eb28dbf6bd1c9d47b231f380bd3c5d1ae032502822b4cb65fa589b97dc8"
FOCUS_REGIONS={"top":(794,629,877,635),"bottom":(794,655,877,661),"left":(793,629,800,661),"right":(870,629,878,661)}
HEADER=b"P6\n1280 800\n255\n"
W,H=1280,800
REGIONS={"title":(565,135,715,176),"next_label":(800,634,867,655),"instruction":(410,195,865,215),"selected_language":(407,398,630,425)}
def pixels(data):
    if len(data)!=len(HEADER)+W*H*3 or not data.startswith(HEADER):
        raise ValueError("Unexpected screenshot format or resolution")
    return memoryview(data)[len(HEADER):]
def compare(candidate,reference,focused=False):
    expected=FOCUS_SHA if focused else REFERENCE_SHA
    if hashlib.sha256(reference).hexdigest()!=expected:raise ValueError("Wrong reference capture")
    a,b=pixels(candidate),pixels(reference)
    errors={}
    for name,(x,y,x2,y2) in (REGIONS | (FOCUS_REGIONS if focused else {})).items():
        total=0;count=0
        for row in range(y,y2):
            i=(row*W+x)*3;j=(row*W+x2)*3
            total+=sum(abs(m-n) for m,n in zip(a[i:j],b[i:j]));count+=j-i
        errors[name]=round(total/count,3)
    match=all(v<=6 for v in errors.values())
    return {"known_language_page":match,"next_focus_required":focused,"mean_absolute_rgb_error":errors,
            "resolution":[W,H],"next_center":[835,645] if match else None,
            "note":"Only the observed RC5 English language page. Unknown layout, theme or resolution must stop. Does not verify account/login."}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("candidate",type=P);p.add_argument("--reference",required=True,type=P)
    p.add_argument("--focused",action="store_true")
    a=p.parse_args();r=compare(a.candidate.read_bytes(),a.reference.read_bytes(),a.focused)
    print(json.dumps(r,indent=2));return 0 if r["known_language_page"] else 1
if __name__=="__main__":raise SystemExit(main())
