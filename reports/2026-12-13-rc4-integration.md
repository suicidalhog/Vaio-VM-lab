# RC4 integration and pre-physical release gate — 2026-12-13

## Verified results

- [RC3 native UEFI and Secure Boot](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49111072498) remain approved for the exact RC3 image.
- [Anaconda discovery](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49132374754) passed: one writable 64 GiB virtual vda, backend_ready and actual anaconda/cockpit processes. Review of screenshot 06-installation-method.ppm shows the Welcome page remained visible after attempted coordinate click. This is not an installation-method or install-completion pass.
- [KDE actual Plasma retest](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49132192307) passed on the RC3 live user's patched local copy: original bottom panel and BreezeLight; applied bottom+top panels and BreezeDark; restored bottom and BreezeLight; exit=0. Original configuration snapshots and pre-restore backup preserved.
- [MangoHud RPM qualification](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131989712) passed: official Fedora source signature verified, exact upstream ImGui patch, reconstructed RPM, clean-container install, visible software-Vulkan HUD, CSV/summary and original parser. The rebuilt binary is local and is not signed by Fedora. CPU power data unavailable in the container. No 32-bit or physical GPU qualification.
- Binary SHA256: 00f1297fbdf25a6570f321e6dee5ce67121a599a8cc056f172527dcf2527e5a6. SRPM SHA256: a13e9e9278faa9e4611b8af79a5405e326f4cb1f3ca962676838708e54b554e7. [Qualified test artifact](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49131989712/artifacts/16684370387).
- [RC4 integrated preflight](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49133015358) passed: 29/29 kit tests, 5/5 cloud tests, 9/9 GUI tabs, theme patch present, default no-HUD and mock eligibility for exact x86_64 backport; affected and mixed RPM rejected. The local RPM is NOT automatically installed or embedded as a replacement in RC4; prefer an official fixed package, or qualify the local package and all installed architectures separately.

## New work

[RC4 composition](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49133135897) uses the preflight-tested source, pinned Fedora KIWI revision, internal checksum, native UEFI and Secure Boot gates. RC3 remains unchanged.

[Full isolated RC3 installation roundtrip](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49132790308) implements an accessibility-based guided flow, following the Fedora QA empty-disk method (https://fedoraproject.org/wiki/QA:Testcase_partitioning_webui_guided_empty). It checks an exact isolated guest DMI, QEMU/KVM, Live overlay, a single empty 64 GiB vda and the review screen; fails closed on ambiguous or unavailable controls. Only the disposable guest disk can be written. If actual installer completion is observed, the harness checks the QCOW2, reads installed files with libguestfs and captures disk-only boot. Screenshot review and actual login are separate acceptance steps. This workflow has not yet completed.

**Release: HOLD.** No installed-disk roundtrip or RC4 image approval yet. No friend intervention requested; no physical PoE FPS or authenticated GFN session measured. RC3 is the verified boot reference. Remaining: full installed disk/reboot and login, exact RC4 image boot and desktop validation, final handoff package and physical testing.
