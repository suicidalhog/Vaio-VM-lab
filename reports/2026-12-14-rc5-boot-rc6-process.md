# RC5 native boot, installed RC4 and RC6 process qualification — 2026-12-14

## RC5 ISO boot acceptance: PASS
[Build 49282968505](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505), [boot-tested ISO](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505/artifacts/16751454055), [evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505/artifacts/16751646624).
ISO SHA256: ce1c1432ee5a4b1706ca71410bebbd404a5435f2fbed231b912cc38452ca7523.
QEMU native UEFI pass 52 s, Secure Boot enforced pass 50 s, 39 payload hashes and 10 GUI tabs verified; embedded checksum and GRUB syntax passed. Artifact expires 2027-01-13 12:44 UTC. RC6 is separate source integration, not included.

## RC4 installed disk and native first-run evidence
[Run 49287257671](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49287257671), [evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49287257671/artifacts/16752422648).
Libguestfs preflight succeeded. Anaconda installed onto sole disposable vda; guest shutdown timed out, QMP quit used for diagnosis, full workflow correctly failed. Independent QCOW2 audit passed: Fedora 45 identity, 35 payload hashes, EFI loader and boot entries. Manifest sha256 60e445f733e052479805b6ece209c9fa8d8096267c5fed783d301cd431556254. Disk-only QEMU command has no ISO/seed/NIC; installed serial explicitly shows OVMF starting Boot0009 Fedora from GPT HD partition and EFI/fedora/shimx64.efi. Screenshot 06-installed-disk-only.ppm was visually reviewed: actual Welcome to Plasma Desktop / Begin Setup screen. Therefore installed native boot to first-run UI was observed, not desktop login, and not a full clean end-to-end pass. Previous run 49282736973 observed guest shutdown but failed supermin before audit; these are separate runs.

[RC5 installation roundtrip](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49331552552) now installs exact RC5 SHA256 and checks all 39 files, including four new resource modules/docs. Captures first-run screen and one keyboard navigation attempt; no account creation or login inferred. The audit was extended with revision-specific fixture tests. An additional RC4 run was triggered by shared harness changes (49331543935). No physical disk or external network attached to the diagnostic boot.

## RC6 process ranking: PASS
[Controlled workload](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49331628052), [result](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49331628052/artifacts/16775624681).
Fedora container restricted to 2 CPUs/1 GiB; ordinary user starts three bounded children. Five same-user processes observed. CPU worker 99.98% of one logical core, RSS 10.55 MiB; 96 MiB touched allocation worker RSS 106.67 MiB and 0% CPU; idle worker 0% CPU, RSS 10.66 MiB. This proves process discrimination under controlled load, not physical VAIO performance. No unrelated process terminated. RC6 preflight 48 tests and 10 tabs was already approved. RC6 remains source only.

Release: RC5 Live boot candidate approved; exact RC5 installation and post-install account/login validation still pending. Physical hardware checks and GFN/game/LSFG measurements remain separate. Do not claim production release or request physical installation before handoff review.
