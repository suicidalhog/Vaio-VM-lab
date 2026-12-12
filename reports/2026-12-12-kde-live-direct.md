# Custom KDE Live acceptance — direct kernel diagnostic

Date: 2026-12-12. [Run 49026104909](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026104909) / [evidence 16638473847](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026104909/artifacts/16638473847).

The existing experimental ISO passed SHA256 verification. QEMU/KVM direct kernel boot with explicit systemd.wants= units completed in 38 seconds; early userspace, GUI smoke, guest exit 0, and UEFI guest indicators were all true. Direct kernel loading bypasses GRUB and is not native-boot certification. Secure Boot was not enforced.

Serial evidence:
- Fedora 45 KDE Plasma Desktop Edition, kernel 7.3.8-300.fc45.x86_64.
- Live root: overlay; 5.8 GiB visible RAM, 533 MiB used and 5.2 GiB available at the early QA snapshot, zram 5.8 GiB unused. This is not a settled KDE idle benchmark.
- display-manager.service active; all 27 bundled payload files passed SHA256.
- Gamescope 3.16.31, MangoHud 0.8.3 RC1 (64/32 bit), GameMode 1.8.2, GOverlay 1.8.0, Mesa Vulkan 26.2.8 (64/32 bit), Qt 6.12.1 and diagnostic packages found.
- Local setup succeeded as ordinary test user; GUI smoke OK: 8 tabs using Xvfb.
- VAIO_LIVE_TESTS_PASSED and VAIO_LIVE_TEST_EXIT=0; QEMU exit 0.
- No runtime gaming, real KDE theme application/restore, installed disk reboot or Secure Boot approval is implied.

Next gates: native UEFI boot of revised ISO (run 49026049010), independent secure firmware boot, interactive install/reboot in disposable disk. Separate real MangoHud capture + RC2 analyzer integration workflow (run 49026619125) tests CSV compatibility using software Vulkan, not physical GPU FPS.
