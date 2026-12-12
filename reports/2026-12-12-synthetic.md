# Synthetic benchmark results — 2026-12-12

Source: [GitHub Actions run 48987142907](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48987142907), [raw artifact 16621768151](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48987142907/artifacts/16621768151). All commands completed successfully.

Environment: Fedora 45 container, Intel Xeon Platinum 8573C hosted VM, 4 vCPUs, cgroup memory limit 6 GiB. This is **not** the Ryzen 7 5825U and **not** the Vega 8.

| Metric | Run 1 | Run 2 | Run 3 | Median |
|---|---:|---:|---:|---:|
| stress-ng CPU matrixprod, bogo ops/s (real time) | 4266.60 | 4343.58 | 4331.79 | 4331.79 |
| stress-ng VM, bogo ops/s (real time) | 65808.02 | 102032.59 | 110036.40 | 102032.59 |
| fio sequential write, MiB/s | 184.17 | 193.79 | 215.31 | 193.79 |
| fio sequential read, MiB/s | 232.73 | 235.51 | 169.65 | 232.73 |

Each stress-ng run was 10 seconds, 2 CPU workers or 1 VM worker (256 MiB); fio used 256 MiB, 1 MiB blocks, direct I/O. The CPU/memory rates are stressor-specific operation counts, not universal performance scores. Disk reflects the virtual storage stack.

- Vulkan instance 1.4.363; device API 1.4.354, Mesa 26.2.8, llvmpipe CPU renderer.
- MangoHud Vulkan layer detected.
- vkcube requested 240 frames, exit 0. This is a render smoke test, not an FPS measurement.
- XDG_RUNTIME_DIR warning was non-fatal.
- No Gamescope/LSFG runtime, PoE FPS, physical thermals, power or battery measurement is implied.

Acceptance: synthetic software pipeline passed; physical performance unverified.
