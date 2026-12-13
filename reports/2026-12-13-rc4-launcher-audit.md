# RC4 launcher capture and installed image audit — 2026-12-13

## Actual RC4 launcher with fixed MangoHud: PASS (short capture)

[Run 49180121984](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49180121984) / [raw evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49180121984/artifacts/16703454307).

The previous failed run 49179404106 showed the actual X11 client named "Vkcube X11" in xwininfo, while xdotool's title search returned no window. The test failed before sending the logging keys, not because of the earlier ImGui abort. Updated the harness to use the observed client ID, confirmed the window and held the configured logging hotkey.

Exact RC4 kit and qualified local x86_64 RPM; Fedora container, llvmpipe software Vulkan, Xvfb/Openbox. The baseline without HUD and overlay-enabled renderer both exited normally (0). Two raw CSVs and two matching summary CSVs were generated and parsed. Main recording: 6266 samples, 8.26 s; second recording: 39 samples, 0.05 s. This is a short integration smoke test, not the prescribed 120-second performance session. Sensor power and temperatures were unavailable. The folder label poe2 is required by the wrapper; the workload was synthetic vkcube, not Path of Exile. No local Vega 8 or cloud gameplay measurements.

[Full 120-second retest](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49180360895) starts the real logging hotkey once, leaves the original launcher duration unchanged and checks automatic stop, matched summary, valid CSV and normal exit. This test is still running. The RPM is not automatically installed in the ISO, is not Fedora-signed as a binary, and remains x86_64 software-qualified only.

## Installed disk verification

Added ci/installed-image-audit.py: only accepts the temporary harness-created 64 GiB QCOW2 without backing files, reads filesystem layout and Fedora 45 identity, copies payload out with guestfish --ro, verifies all 35+ manifest entries, disallows symlinks, duplicate entries, traversal, missing or untracked files, and inspects EFI and BLS boot files. It deliberately does not certify native boot or desktop login. [Eight unit tests passed](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49180276646). No actual installed QCOW2 has yet been audited; the current WebUI installation run was left untouched to avoid cancellation. Apply the audit in a subsequent installation attempt or to its retained image when available.

[WebUI roundtrip 49179364828](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49179364828) is still in the installation step at last check. Do not count that state as progress within Anaconda. No verified installed disk or disk-only reboot yet.

Release HOLD: exact RC4 native UEFI, Secure Boot, integrated theme restoration, code, and short x86_64 software-Vulkan launcher capture are approved; full duration, installation and actual installed boot/login remain gates. The physical tester is not needed yet.
