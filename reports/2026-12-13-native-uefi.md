# Native UEFI acceptance — VAIO KDE RC2

[Compose run 49026049010](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026049010), [candidate artifact](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026049010/artifacts/16640360825), [boot evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026049010/artifacts/16640490983).

Verified from evidence native/result.json and ISO.sha256:
- ISO SHA256: `72e3a5f54aee2b5c4b2be2c39b40d0a0a7ae47c7e44a7b04c0d96b9291f0c4b8`.
- Native UEFI boot and QA: PASS, elapsed 52 seconds, QEMU exit 0, early userspace true, GUI tests true, guest exit zero true, UEFI true, Secure Boot false, no timeout.
- Three GRUB configurations passed syntax verification. Candidate artifact published; expiry 2026-12-15 21:36 UTC.
- Not a final release; installed disk, Secure Boot and physical hardware remain separate gates.

Independent firmware rerun [49107303558](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49107303558). MangoHud source test [49107280960](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49107280960) adds missing C++ development linker package after previous failure to find -lstdc++. Cloud analyzer QA [49107383303](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49107383303): five synthetic tests passed; see [protocol](../docs/poe-cloud-lab.md). No cloud game session or local GPU benchmark has been executed. Never share Steam credentials in CI.
