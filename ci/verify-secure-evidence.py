#!/usr/bin/env python3
"""Verify actual secure UEFI guest evidence, including the RC2 xtrace format."""
import json,re,sys
from pathlib import Path

def verify(result, serial):
    lines=serial.replace("\r","").splitlines()
    required=("early_userspace","gui_tests_passed","guest_exit_zero","uefi_guest")
    base=(result.get("mode")=="native-uefi" and result.get("qemu_exit")==0
          and result.get("timed_out") is False and all(result.get(k) is True for k in required))
    exact="VAIO_SECUREBOOT_VALUE=1" in lines
    # RC2 emitted printf and od separately under set -x; only recognize the
    # complete known sequence with the canonical EFI SecureBoot GUID.
    trace=re.search(r"^VAIO_SECUREBOOT_VALUE=\+ od -An -tu1 -j4 -N1 /sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c\n\+ tr -d ' '\n1$", "\n".join(lines),re.M) is not None
    mok="SecureBoot enabled" in lines and "SecureBoot disabled" not in lines
    markers=all(k in lines for k in ("VAIO_BOOT_FIRMWARE=UEFI","VAIO_LIVE_USERSPACE_REACHED","VAIO_LIVE_TESTS_PASSED","VAIO_LIVE_TEST_EXIT=0"))
    return {"native_boot":base,"guest_markers":markers,"mokutil_enabled":mok,"efi_value_1":exact or trace,"passed":base and markers and mok and (exact or trace)}

if __name__=="__main__":
    folder=Path(sys.argv[1])
    result=verify(json.loads((folder/"result.json").read_text()),(folder/"serial.txt").read_text(errors="replace"))
    (folder/"secure-verdict.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    sys.exit(0 if result["passed"] else 1)
