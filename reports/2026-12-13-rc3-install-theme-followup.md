# RC3 — installation and KDE follow-up, 2026-12-13

The RC3 ISO remains unchanged (SHA256 bea71496930b409d42189892ac61020b049c2eb109f4c7df8dcfd09491990489). Native UEFI and Secure Boot were qualified in run 49111072498. Physical handoff remains on hold.

## Observed installer result

[RC3 installer run](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131555021) / [screenshots and serial](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131555021/artifacts/16684135232).
The corrected disk preflight passed. The final screenshot shows the actual Fedora 45 KDE Anaconda WebUI welcome page. The watcher did not emit its marker to serial; nohup reported appending to nohup.out. The watcher now redirects inside the detached process. The next diagnostic captures the installation-method page after the verified backend marker, without committing any partition writes. [Run](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49132374754). No complete installation or disk-only reboot yet.

## Observed desktop result

[RC3 Plasma run](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131560513) / [evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131560513/artifacts/16683427852).
Serial shows original bottom panel; BreezeDark applied; bottom,top panels; original bottom panel restored; restore backup created. The final scheme comparison failed (exit 1), so full appearance restore is not approved. A candidate patch captures the effective scheme and restores exact configuration snapshots, then checks the effective scheme. The test measures the original and restored panel set and color. It modifies only the disposable live user's local copy, not the RC3 ISO. [Retest](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49132192307).

## MangoHud RPM

[Second attempt](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131579587) confirmed the exact source package metadata but failed because Fedora 45's key package stores the GPG keys in /usr/share/pki/rpm-gpg. Updated the path, retained package integrity and source signature checks. [Third attempt](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131989712). No RPM backport is approved or included in RC3.

Release gate: HOLD. Install and reboot, full theme restoration, qualified benchmark mode and final handoff review are outstanding. Physical GPU and cloud gameplay measurements remain separate.
