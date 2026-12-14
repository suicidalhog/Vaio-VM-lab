# Gaming Readiness — RC6 development layer

Open Recursos in Control Center or run as ordinary user:
```bash
python3 gaming-readiness.py --mode local --storage --output local-preflight.json
python3 gaming-readiness.py --mode cloud --output cloud-preflight.json
```
A default 2-second sample ranks the current user's processes by RSS and CPU usage relative to one logical core. RSS includes shared memory, so don't sum it as exclusive RAM. The process start time distinguishes reused PIDs. Reports list process names and IDs but never argv, environment, account names or tokens; review before sharing. This is not a daemon, and does not kill processes.

Optional kit inventory scans only logs/backups in the local VAIO kit with a bounded entry/depth budget, without following symlinks or counting hard links twice. Apparent and allocated sizes are descriptive; shared filesystem extents and partial scans mean they cannot predict reclaimable space. No deletion.

The low-memory and low-space warnings are conservative heuristics, not mandatory game requirements: RAM available below 2 GiB or 12% of total, root space below 15 GiB or 8%. The absence of a command in PATH does not mean a Flatpak or graphics driver is unavailable. Local mode flags tool availability; cloud mode keeps remote FPS and local decoding separate. Compare with Resource Lab before and after closing unused applications manually.

No changes to system services, security, ZRAM, swap, firmware, clocks or power. Physical AMD testing remains required.