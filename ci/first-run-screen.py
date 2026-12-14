#!/usr/bin/env python3
"""Recognize only the known RC5 Plasma language page, using actual CI screenshot.

This is a narrowly scoped fail-closed navigation guard, not OCR, login proof,
or a general GUI driver. No credentials or disk modification.
"""
import argparse,hashlib,json,pathlib
P=pathlib.Path
REFERENCE_SHA="66dad2600ed2d9e5f1944ce8e0e6c705a7c1913b04b61b0283562533f00afabb"
HEADER=b"P6\n1280 800\n255\n"
W,H=1280,800
REGIONS={"title":(565,135,715,176),"next_label":(800,634,867,655),"instruction":(410,195,865,215),"selected_language":(407,398,630,425)}
def pixels(data):
    if len(data)!=len(HEADER)+W*H*3 or not data.startswith(HEADER):
        raise ValueError("Unexpected screenshot format or resolution")
    return memoryview(data)[len(HEADER):]
def compare(candidate,reference):
    if hashlib.sha256(reference).hexdigest()!=REFERENCE_SHA:raise ValueError("Wrong reference capture")
    a,b=pixels(candidate),pixels(reference)
    errors={}
    for name,(x,y,x2,y2) in REGIONS.items():
        total=0;count=0
        for row in range(y,y2):
            i=(row*W+x)*3;j=(row*W+x2)*3
            total+=sum(abs(m-n) for m,n in zip(a[i:j],b[i:j]));count+=j-i
        errors[name]=round(total/count,3)
    match=all(v<=6 for v in errors.values())
    return {"known_language_page":match,"mean_absolute_rgb_error":errors,
            "resolution":[W,H],"next_center":[835,645] if match else None,
            "note":"Only the observed RC5 English language page. Unknown layout, theme or resolution must stop. Does not verify account/login."}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("candidate",type=P);p.add_argument("--reference",required=True,type=P)
    a=p.parse_args();r=compare(a.candidate.read_bytes(),a.reference.read_bytes())
    print(json.dumps(r,indent=2));return 0 if r["known_language_page"] else 1
if __name__=="__main__":raise SystemExit(main())
