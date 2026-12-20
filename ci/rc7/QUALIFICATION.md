# RC7 — Qualification handoff (2026-12-19)

RC7 remains a development branch. The existing RC6 ISO is a protected reference candidate, not an RC7 release.

| Gate | Evidence | Result |
| --- | --- | --- |
| Fedora 45 package transaction, signature rejection, old kernel retention in container | Actions run 49803442496 | Pass in isolated container; no kernel boot |
| KDE/VAIO user checkpoint and maintenance logic | Actions run 49837222542 | Pass: 27 regression tests |
| Interactive login to installed RC6 on disposable QEMU clone | Actions run 49802563977 | Failed before VM launch: KVM access unavailable |
| Same installed login with KVM/TCG fallback | Actions run 49837390302 | Failed in TCG before installation. Live disk preflight marker absent. No login attempted. |
| Live installation and first greeter on disposable clone | [Actions run 50297713840](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50297713840) | Installation, clean shutdown and disk audit passed. The interactive login test failed before any password was submitted. |

| Repeat RC6 install / two interactive password logins | [Actions run 50557009326](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50557009326) | Pass: KVM, two distinct boot IDs, normal user, SELinux enforcing, firewalld active, locked root, clean exits. |
| RC7 Control Center / real CLI | [Actions run 50557904857](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50557904857) | Pass: 11 tabs, 6 command bindings, guide, checkpoint/cancel/restore and reinstall checks in Fedora container. |
| RC7 integrated ISO composition | [Actions run 50556667655](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50556667655) | In progress at this checkpoint; no ISO approval yet. |
| RC7 candidate USB and installed qualification | [Actions run 50558377570](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50558377570) | In progress; waits for exact source commit b9e6583 and successful composition. Requires checksummed artifact and native Secure Boot via USB at 4 GiB, clean disk audit, two password logins, 11-tab GUI and maintenance checkpoints. |

On 18 December the Live installer used KVM. The private clone started in TCG and reported SELinux enforcing, active firewalld, locked root, password set for the ordinary QA user, verified kit files and a greeter session. The screen reader did not identify the expected login prompt. The harness stopped without typing. Neither a successful authenticated desktop session nor a restart after login has been demonstrated. Only pre-installation desktop frames and JSON summaries were uploaded. No login frame or password was collected as an artifact.

The regression tests exercise empty/missing configs, cancellation, symlinks, hard links, FIFO, oversized/corrupt checkpoints, ambiguous JSON, concurrent modification, lock contention, partial restore rollback, preservation of independent edits, payload integrity, DNF exit codes and blocking upgrades without the required audit/backup. They do not run sudo or DNF.

## Outstanding release gates

- [x] Complete clean RC6 reference ISO installation and two password-based Plasma sign-ins with a precreated ordinary test user; verify SELinux enforcing, firewall, locked root and untouched RC6 reference.
- [ ] Repeat the same gate on the integrated RC7 ISO, including both maintenance checkpoints and 11-tab GUI.
- [ ] Validate pristine OOBE user creation instead of the test fixture.
- [ ] Negative authentication test (wrong password rejected), privilege boundaries and normal password change.
- [ ] Boot the updated kernel, then the retained prior kernel; a successful container transaction cannot establish this.
- [x] Integrate maintenance/recovery tools into the RC7 Control Center and validate in a Fedora container.
- [ ] Finish the integrated RC7 ISO composition and verify its exact bootable artifact.
- [ ] Test backup restoration and recovery media with separate disposable system disk; checkpoint is not a system image or full data backup.
- [ ] Verify final ISO checksum, clean Live session, Secure Boot, installer, first login and restart.
- [ ] Physical VAIO validation: AMD graphics, Wi-Fi/Bluetooth, audio, sleep/resume, battery, SSD, and thermal behavior.
- [ ] Release only after gates are verified. Do not represent this branch as a bootable RC7 ISO.

No host disk modification, physical hardware testing, stable ISO publication or merge to main was performed in this iteration. The current candidate is not a stable release. The 4 GiB USB VM test is not a benchmark of the actual VAIO.

## Expanded qualification — 2026-12-19

- [Actions run 50558684060](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50558684060): real QEMU sparse synthetic disk recovery tests passed (3 cases). The PAM job passed native command-line user creation, privilege boundaries, wrong password rejection, and correct password acceptance, but failed password change. This does not demonstrate the graphical OOBE.
- [Actions run 50558960731](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50558960731): repeat PAM and image check with CrackLib dictionaries installed, pending at time of writing.
- [Actions run 50558692500](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50558692500): RC6 reference full private QCOW2 + EFI backup, simulated loss, independent restore and second desktop boot; pending. No physical disk or remote backup media.
- [Actions run 50558918192](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/50558918192): bounded CPU/RAM instrumentation and 5 kernel-evidence validator tests passed. These are runner metrics and synthetic validator cases, not physical performance or three native kernel boots.
- [Physical test protocol](PHYSICAL-QUALIFICATION.md) includes non-destructive USB testing, Ryzen 7 5825U/Radeon and peripherals, and a three-boot kernel/fallback evidence procedure.
- The running RC7 composition and candidate qualification retain their original checkout; the new image-recovery test must also be executed against the exact RC7 candidate before final qualification.

Remaining: native graphical account creation, complete PAM lifecycle on actual installed RC7, three native kernel boots after genuine update, full virtual OS restoration confirmation, physical performance and hardware tests. No final release.
