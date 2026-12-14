# RC5 efficiency qualification — 2026-12-14

## Adaptive dashboard: PASS
[Three alternating repetitions and recording regression](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275605210), [raw artifacts](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275605210/artifacts/16744926452).
Each 12 s trial excludes initial Tk geometry. RC4 inactive: 6 reads and 6 draws in each trial; CPU time 50.023, 49.058, 49.130 ms, median 49.130 ms; RSS median 35.18359375 MiB. RC5 inactive: 0 reads and 0 draws in each trial; CPU time 40.839, 41.063, 40.225 ms, median 40.839 ms; RSS median 35.08203125 MiB. Descriptive process CPU reduction 16.9%; not system CPU, GPU or battery savings. RC5 active dashboard: 6 reads/6 draws; explicit recording on secondary tab: 6 reads/0 draws and CSV produced. Real container/Xvfb execution, not physical VAIO.

## Visual-lite apply/restore: PASS (configuration)
[Actual Plasma Wayland test](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275106738), [serial and screenshots](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49275106738/artifacts/16745785420).
Both KWin keys originally absent, set false, restored absent. Panel arrangement and color scheme unchanged, Plasma active, exit 0. IMPORTANT: loadedEffects lists were identical; blur and contrast were already not loaded by the VM. The 30 s single-session resource captures (baseline CPU median 0.1%, light 0.075%, available memory 3144.828 vs 3141.721 MiB, GPU busy null) do NOT demonstrate GPU or RAM savings. Physical AMD A/B testing required.

## Change-only local setup: PASS
[Final preflight](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282697344), [logs](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282697344/artifacts/16748699303).
Previous equality test failed, reporting 44 writes on identical input. Replaced comparison with checked SHA256 from coreutils and mode; added exclusive setup lock and same-filesystem atomic replacement. 41 tests and 10 GUI tabs passed. First setup wrote 44 kit destinations, identical reinstall wrote 0 and preserved all 44, inodes/mtime/hash unchanged, no new backups. One document update wrote 1, preserved 43 and backed up previous bytes. Temporary scratch/lock creation is not included in destination count; no claim of zero total disk I/O.

## Image and install
RC4 still unchanged. [Prior installation](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49273379252) reported Anaconda completion and reboot requested, then both reboot and guest poweroff waits timed out; installed image was discarded without audit. [New roundtrip](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282736973) preserves the disposable disk after a shutdown timeout via QMP quit for diagnostic read-only audit and disk-only boot. The non-clean guest-close path explicitly cannot pass the full shutdown gate. It is not production recovery advice and never attaches physical disks.
[RC5 ISO composition](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505) started from exact tested source 54997180b8825e8d658b618a177615b513c82cd7, pinned upstream KIWI revision, mandatory embedded checksum, native UEFI and Secure Boot, ten-tab marker. Not yet an approved ISO. Install/reboot/login and physical measurements remain gates. No intervention requested from friend.
