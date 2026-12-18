# RC7 — Qualification handoff (2026-12-18)

RC7 remains a development branch. The existing RC6 ISO is the exact reference candidate, not an RC7 release.

| Gate | Evidence | Result |
| --- | --- | --- |
| Fedora 45 package transaction, signature rejection, old kernel retention in container | Actions run 49803442496 | Pass in isolated container; no kernel boot |
| KDE/VAIO user checkpoint and maintenance logic | Actions run 49837222542 | Pass: 27 regression tests |
| Interactive login to installed RC6 on disposable QEMU clone | Actions run 49802563977 | Failed before VM launch: KVM access unavailable |
| Same installed login with KVM/TCG fallback | Actions run 49837390302 | Failed in TCG before installation. Live disk preflight marker absent. No login attempted. |

The follow-up checks the runner's device ACL again immediately before QEMU and allows more time for the Live desktop in software emulation. Only the two pre-installation desktop frames are eligible for upload alongside the JSON summaries. No login frame or password is collected as an artifact. Check the new run separately before changing the verdict.

The regression tests exercise empty/missing configs, cancellation, symlinks, hard links, FIFO, oversized/corrupt checkpoints, ambiguous JSON, concurrent modification, lock contention, partial restore rollback, preservation of independent edits, payload integrity, DNF exit codes and blocking upgrades without the required audit/backup. They do not run sudo or DNF.

## Outstanding release gates

- [ ] Complete clean ISO installation and two password-based Plasma sign-ins with a precreated ordinary test user; verify SELinux enforcing, firewall, locked root and untouched RC6 reference.
- [ ] Validate pristine OOBE user creation instead of the test fixture.
- [ ] Negative authentication test (wrong password rejected), privilege boundaries and normal password change.
- [ ] Boot the updated kernel, then the retained prior kernel; a successful container transaction cannot establish this.
- [ ] Integrate maintenance/recovery tools into the RC7 Control Center and rebuild the final ISO.
- [ ] Test backup restoration and recovery media with separate disposable system disk; checkpoint is not a system image or full data backup.
- [ ] Verify final ISO checksum, clean Live session, Secure Boot, installer, first login and restart.
- [ ] Physical VAIO validation: AMD graphics, Wi-Fi/Bluetooth, audio, sleep/resume, battery, SSD, and thermal behavior.
- [ ] Release only after gates are verified. Do not represent this branch as a bootable RC7 ISO.

No host disk modification, physical hardware testing, final ISO publication or merge to main was performed in this iteration.
