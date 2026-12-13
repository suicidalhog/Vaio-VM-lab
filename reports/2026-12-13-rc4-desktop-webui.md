# RC4 integrated desktop and installer automation follow-up — 2026-12-13

The boot-approved image is unchanged: VAIO-Fedora45-KDE-RC4.iso, SHA256 e85de2c143c72718032b3ba7215cc77e8d9c5b59a6bafe0e0abc596beeb85829. [ISO artifact](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49133135897/artifacts/16684708998), retained until 2027-01-12. Native UEFI and Secure Boot already passed.

## Integrated KDE test: PASS

[Run 49175712864](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49175712864) / [serial and screenshots](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49175712864/artifacts/16702067065). The exact RC4 image's own installed user copy was tested without external patching. Original bottom panel and BreezeLight; applied bottom/top and BreezeDark; restored bottom panel and BreezeLight. Backup created, exit 0.

## Installer

[Run 49175697838](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49175697838) / [evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49175697838/artifacts/16702097222): actual backend and disk preflight passed. The screenshot changed after the tablet click, but it still shows the Welcome page, with focus on the language list. Do not count navigation as successful. AT-SPI reports Slitherer and an Anaconda Web UI frame, but not the required individual controls, including on the recorded installer bus.

New [WebUI roundtrip](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49179364828) uses upstream version-90 selectors from the [official Anaconda test suite](https://github.com/rhinstaller/anaconda-webui/tree/90/test/helpers). It creates one empty 64 GiB QCOW2, no physical block device; QEMU user networking uses restrict=on and a fixed host loopback-only forwarded port, not an external network or public installer API. A guest relay requires the exact DMI marker, Live overlay, one empty disk and backend readiness. The host browser connects to the relayed WebUI on loopback, requires the selected erase-all scenario and only vda in review, and aborts on existing-data confirmation or unknown UI. No production settings or authorization policies are changed. If installation success is observed, the harness shuts the VM down, inspects the resulting disk read-only and boots without either CD or NIC. Disk-only login remains a separate verification; do not equate a screenshot with automatic login approval. This new test has not yet completed.

## MangoHud actual RC4 launcher

[Run 49175926221](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49175926221) / [evidence](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49175926221/artifacts/16701684610): qualified x86_64 RPM accepted by the actual guard, baseline vkcube completed with no HUD, overlay-enabled renderer started on llvmpipe, but no raw CSV or summary was captured and the wrapper's normal exit was not recorded. Do not classify the absence of a CSV as the old ImGui abort. Test now starts a window manager, checks actual X11 windows and holds hotkeys briefly. The next attempt failed during dependency installation because xorg-x11-utils no longer resolves in Fedora 45; replaced with the executable provide /usr/bin/xwininfo. [Retry](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49179404106). No 32-bit/physical GPU qualification, no RPM replacement in the ISO and no game FPS estimate.

Release decision: HOLD until installation/reboot and remaining integration gates are reviewed. Physical testing is not requested yet.
