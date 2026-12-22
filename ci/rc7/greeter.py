"""Check a local disposable Plasma login screen. No frames or OCR text in logs."""
import re
import subprocess
import time


def wake(qmp, sock):
    # Plasma Login hides its controls behind the clock until an input event.
    qmp(sock,[("send-key",{"keys":[{"type":"qcode","data":"shift"}],"hold-time":70})])


def labels(words, user):
    flat = re.sub(r"[^a-z0-9]", "", words.lower())
    if any(t in flat for t in ("username","fullname","confirmyourpassword","beginsetup","welcometoplasma")):
        return False
    user_seen = user in flat
    password = "password" in flat
    actions = sum(x in flat for x in ("restart","shutdown","sleep","other","hibernate"))
    return (user_seen and password) or ((user_seen or password) and actions >= 2)


def visible(qmp, sock, screen, user="vaioqa"):
    # A greeter session can precede the first painted frame. Do not send any
    # credential until we can identify the UI in this isolated, single-user VM.
    end = time.monotonic()+115
    attempts = 0
    while time.monotonic()<end:
        wake(qmp,sock)
        time.sleep(2.5)
        attempts += 1
        try:
            qmp(sock,[("screendump",{"filename":str(screen)})])
            data=screen.read_bytes()
        finally:
            screen.unlink(missing_ok=True)
        parts=[]
        for options in [None, ["-colorspace","Gray","-resize","200%","-negate","-contrast-stretch","1%x1%"],
                        ["-colorspace","Gray","-resize","200%","-threshold","77%","-negate"]]:
            buf=data
            if options:
                buf=subprocess.check_output(["convert","ppm:-",*options,"png:-"],input=data,
                                            stderr=subprocess.DEVNULL,timeout=12)
            words=subprocess.check_output(["tesseract","stdin","stdout","--psm","11"],input=buf,
                                          stderr=subprocess.DEVNULL,timeout=15).decode(errors="ignore")
            parts.append(words)
            if labels(" ".join(parts),user):
                print("Verified greeter controls on attempt",attempts,flush=True)
                return True
        time.sleep(3)
    return False
