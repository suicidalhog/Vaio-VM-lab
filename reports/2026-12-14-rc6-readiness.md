# RC6 on-demand gaming readiness — 2026-12-14

RC5 remains a separate image composition from its already tested source. No RC6 ISO is published or assumed approved.

## Implemented
- gaming-readiness.py: read-only 2/3/5-second current-user process samples, top 12 by RSS and CPU, stable PID/start-time identity, missing values preserved, no argv or environment capture.
- Optional bounded scan of the kit logs/backups (no traversal of symlinks, duplicate hardlinks counted once, partial scans flagged). No deletion or guaranteed reclaim estimate.
- Local gaming preflight flags memory/disk headroom and command availability. Cloud mode separates GFN observations from local GPU performance. The thresholds are heuristic, not game requirements; a missing PATH command does not establish a missing Flatpak or driver.
- Integrates three new actions into the existing Recursos tab without adding an always-running service or an eleventh tab. User chooses the JSON destination; file creation refuses overwrite.
- [RC6 preflight](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49287521416) runs the original kit, cloud, resource, setup and readiness tests, GUI smoke and actual local/cloud reports as an ordinary Fedora user. Pending at report creation.

## RC4 installation progress
[Run 49282736973](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282736973) confirms installer success, review, guest shutdown verified, no diagnostic QMP quit. It then fails at virt-cat with supermin exit 1. Disk audit and disk-only boot not attempted. This is an audit-host failure, not evidence that the installed Fedora cannot boot. The temporary disk was discarded.

[Retry 49287257671](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49287257671) qualifies the libguestfs appliance before installing: only on the disposable hosted runner, ensure the current kernel is readable for supermin, run libguestfs-test-tool with debugging, then create a scratch raw image and test read-only filesystem access. A failed preflight aborts before another installer operation. No host/physical disk is attached to QEMU.

[RC5 ISO composition](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505) still in progress at report creation. Physical delivery remains on hold until installed disk integrity, actual native boot and desktop verification are reviewed. No changes to security services, firmware, clocks, or power limits by these new modules.

## Verified integration result
Run 49287521416 succeeded: 29 kit + 5 cloud + 7 resource + 7 readiness tests (48 total), 10 GUI tabs, no-HUD baseline, identical setup 0/46 destination writes and one document update 1/46 with backup. Actual local/cloud JSON reports were produced as ordinary user; artifact 16752271109. Local scan completed without truncation, correctly flagged missing commands in minimal container, scanned log/backup directories; cloud returned cloud-separate. The only observed same-user process was the collector; competitive workload ranking still needs real-world/controlled multi-process validation. Do not interpret the container's host-visible memory capacity or filesystem free space as VAIO measurements.
