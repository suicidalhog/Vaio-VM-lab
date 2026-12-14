# RC4 — Anaconda completion and full-duration benchmark, 2026-12-14

## Actual Anaconda result

[Run 49179364828](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49179364828) / [screenshots, installer text and serial](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49179364828/artifacts/16703559832).

The browser reached the review page, confirmed the sole 64 GiB vda, guided use-entire-disk scenario, and the actual proposed layout: EFI, ext4 /boot and Btrfs / and /home. Anaconda then displayed "Successfully installed" and requested reboot. The browser completion marker and result JSON confirm installation_performed=true.

The host's subsequent QMP system_powerdown request timed out after 120 seconds. The temporary guest disk was discarded during cleanup. No independent disk audit, native installed boot or KDE login was observed. This is a successful installer operation, not an approved end-to-end installation roundtrip.

The new harness requests Reboot using Anaconda's own success-page button. With QEMU -no-reboot, the guest reset should exit QEMU; if that does not occur, the harness attempts an explicit guest systemctl poweroff and requires clean process exit. It never forcibly resets and then treats a running disk as clean. After exit it checks QCOW2 structure and invokes the separately unit-tested read-only installed image auditor, then starts the same disk and NVRAM without ISO, seed or NIC. Actual installed boot and login evidence must still be reviewed.

[New installation roundtrip 49273379252](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49273379252). RC4 ISO unchanged: SHA256 e85de2c143c72718032b3ba7215cc77e8d9c5b59a6bafe0e0abc596beeb85829. The original 35 payload hashes were confirmed in the native boot evidence. The installed auditor requires the expected files, all manifest hashes and EFI/BLS boot files.

## Full-duration launcher capture: PASS

[Run 49180360895](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49180360895) / [raw CSV and summary](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49180360895/artifacts/16703214884).

- RC4 original launcher, exact qualified x86_64 backport, Xvfb/Openbox, llvmpipe CPU renderer, synthetic vkcube.
- 119.808 seconds recorded, 94,747 valid samples, one raw CSV and corresponding summary.
- Baseline and capture exited normally (0); automatic 120-second stop and original analyzer passed.
- Temperatures/power unavailable; the wrapper uses the poe2 profile directory, but the workload was NOT Path of Exile. These numbers must not be presented as physical VAIO FPS. This is a single capture, not a three-run eligible recommendation set.
- The fixed local RPM is separate from the ISO, is not a Fedora-signed binary, and has no i686 or physical GPU approval. Default launch continues without MangoHud.

**Release remains HOLD** until installed image integrity and native disk-only boot/login are verified and the handoff is reviewed. No physical tester intervention requested yet.
