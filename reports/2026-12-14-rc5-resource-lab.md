# RC5 Resource Lab — 2026-12-14

## Release separation

RC4 is unchanged, boot-approved, and has a complete 119.808-second synthetic MangoHud recording plus successful Anaconda completion. [Installation roundtrip](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49273379252) was still executing at the latest check; independent installed-disk audit and native disk-only boot remain pending. No physical tester requested. RC5 is a source integration candidate; no RC5 ISO yet.

## Changes implemented

- Adaptive Control Center polling: 2 s when dashboard visible, skip hardware sampling and periodic chart rendering on other tabs or minimized; wake-up checks at 5/15 s. Explicit CSV recording keeps 2 s sampling, with chart rendering only on the visible dashboard. Reset CPU tick baseline after pause.
- New tenth tab Recursos: reversible visual effects controls, bounded resource capture and comparison.
- Visual-lite profile changes only KWin blurEnabled and contrastEnabled in user configuration; atomic per-key backup, lock, write verification, rollback and restoration, no compositor shutdown or system changes. Real Plasma validation still running.
- Resource Lab reads MemAvailable, swap usage, CPU deltas, PSI memory/CPU/I/O, GPU busy if exposed, whole-device I/O rates and root capacity. No process kill, no cache purge, no auto tuning. Comparisons require equal declared scenario, duration, cadence, host tag, display, kernel, session type and workload. Missing metrics are null. Repeat three times; no causal guarantee or physical game FPS claim.
- Local setup now compares contents and modes before writing. Only changed files get backups, identical files retained, no new persistent backup folder for identical reinstall. Temporary staging still uses scratch files. This final change is undergoing an additional integration test.

## Evidence

[Initial RC5 preflight](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49274953294) passed 29 kit tests, 5 cloud tests, 7 resource/rollback tests, ten GUI tabs, safe no-HUD baseline and a 10-second, five-sample resource capture in Fedora container. Fake KDE tests exercise transaction behavior, not actual loaded effects.

[First dashboard timing](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275315886) observed RC4 6 sensor reads/7 draw calls and RC5 0 sensor reads/1 draw call in 12 seconds with another tab selected. The run failed its strict zero-draw assertion because the initial Tk layout draw was included; corrected the measurement to exclude initial widget geometry, and retain partial artifacts. Process CPU time and RSS in this single software-rendered test are noisy and do not prove physical savings. [Alternating three-trial retest](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275605210) also checks active dashboard and explicit recording regression.

[Actual Plasma visual-lite test](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275106738) applies and restores on exact RC4 Live VM, checks panels/colors unchanged, records 30 s resource observations per condition. [Updated RC5 integration and change-only reinstall](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275524694) checks identical-file inode, mtime, hash and backup count, then one document update with old contents backed up. Both still pending at last check.

## Next release gates

Finish RC4 installation roundtrip, verify desktop login; finish visual-lite actual Plasma and overhead/reinstall tests; compose RC5 only after reviewing results, then repeat native UEFI/Secure Boot, installed-system and physical handoff gates. Do not enable experimental hardware tuning on a third-party PC. Keep SELinux, firewall, ZRAM, swap, TRIM, system updates and original driver stack. Physical Vega 8, SSD and real GeForce NOW observations still required.
