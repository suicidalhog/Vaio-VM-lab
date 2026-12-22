#!/usr/bin/env python3
"""Native Fedora accounts and PAM authentication, disposable container only."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import pexpect

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def run(*args, **kw):
    return subprocess.run(args, check=True, text=True, **kw)

def login(password, expected):
    # su is invoked by an ordinary account; root must not bypass PAM.
    child = pexpect.spawn("/usr/sbin/runuser", ["-u", "vaioactor", "--",
                          "/usr/bin/su", "-s", "/bin/bash", "vaiotarget", "-c",
                          "test $(id -un) = vaiotarget && printf 'AUTH_OK'"],
                          encoding="utf-8", timeout=25)
    try:
        child.expect(r"(?i)password:")
        child.sendline(password)
        child.expect(pexpect.EOF)
        accepted = "AUTH_OK" in child.before
        child.close()
        require(accepted == expected and
                ((child.exitstatus == 0) if expected else (child.exitstatus not in (None, 0))),
                "Unexpected PAM result")
    finally:
        child.close(force=True)

def change_password(old, new):
    child = pexpect.spawn("/usr/sbin/runuser", ["-u", "vaiotarget", "--", "/usr/bin/passwd"],
                          encoding="utf-8", timeout=25)
    phase = "current-password"
    try:
        child.expect(r"(?i)(?:current|old)[^:]*password:")
        child.sendline(old)
        phase = "new-password"
        child.expect(r"(?i)new[^:\\r\\n]*password:|(?i:password new):")
        child.sendline(new)
        phase = "repeat-password"
        child.expect(r"(?i)(?:retype|repeat|confirm)[^:]*password:")
        child.sendline(new)
        child.expect(pexpect.EOF)
        child.close()
        require(child.exitstatus == 0, "Native password change failed")
    except (pexpect.EOF, pexpect.TIMEOUT):
        # Log only a fixed classification, never pexpect buffers or credentials.
        words = str(child.before).lower()
        categories = [name for name in ("authentication token manipulation error",
                      "permission denied", "password unchanged", "bad password",
                      "authentication failure", "password has been already used",
                      "only root can", "not found", "cannot lock", "not exist", "too similar", "too long", "too short", "dictionary check",
                      "not enough", "no password supplied", "password is the same",
                      "consecutive", "cracklib", "password quality check", "error while reading",
                      "too many", "less than", "user name")
                      if name in words]
        print("Password-change phase:", phase, "categories:", categories, flush=True)
        raise
    finally:
        child.close(force=True)

def main():
    require(os.geteuid() == 0 and Path("/.dockerenv").exists()
            and Path("/run/vaio-auth-lab").read_text().strip() == "disposable"
            and not any(Path("/dev", n).exists() for n in ("sda", "vda", "nvme0n1")),
            "Disposable isolated lab required")
    os.environ.update(LANG="C", LC_ALL="C")
    require("VERSION_ID=45" in Path("/etc/os-release").read_text().replace('"', ''),
            "Fedora 45 required")
    report = {"environment": "Fedora 45 container", "oobe_verified": False,
              "graphical_login_verified": False, "checks": {}}
    checks = report["checks"]
    password = "Aa1!" + secrets.token_urlsafe(12)
    new = "Bb2!" + secrets.token_urlsafe(12)
    wrong = "Cc3!" + secrets.token_urlsafe(12)
    try:
        for user in ("vaioactor", "vaiotarget"):
            run("/usr/sbin/useradd", "-m", "-s", "/bin/bash", user)
        checks["native_user_creation"] = True
        run("/usr/sbin/chpasswd", input="vaiotarget:" + password + "\n",
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        groups = subprocess.check_output(["id", "-nG", "vaiotarget"], text=True).split()
        require("wheel" not in groups, "Ordinary account gained wheel")
        for path in ("/etc/shadow", "/etc/passwd"):
            p = subprocess.run(["runuser", "-u", "vaiotarget", "--", "test", "-w", path])
            require(p.returncode == 1, "Ordinary user can modify system account database")
        checks["ordinary_privileges"] = True
        login(wrong, False)
        checks["wrong_password_rejected"] = True
        login(password, True)
        checks["correct_password_accepted"] = True
        change_password(password, new)
        checks["native_password_change"] = True
        login(password, False)
        checks["old_password_rejected"] = True
        login(new, True)
        checks["new_password_accepted"] = True
        run("/usr/sbin/usermod", "-L", "vaiotarget")
        login(new, False)
        checks["locked_account_rejected"] = True
        run("/usr/sbin/usermod", "-U", "vaiotarget")
        login(new, True)
        checks["unlocked_account_accepted"] = True
    finally:
        report["passed"] = len(checks) == 9 and all(checks.values())
        Path("/evidence/auth.json").write_text(json.dumps(report, indent=2)+"\n")
        print(json.dumps(report, indent=2), flush=True)
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    # No exception details from pexpect: they can include terminal output.
    try:
        sys.exit(main())
    except Exception as exc:
        print("Auth lab interrupted:", type(exc).__name__, file=sys.stderr)
        sys.exit(1)
