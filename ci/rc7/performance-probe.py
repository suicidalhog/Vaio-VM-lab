#!/usr/bin/env python3
"""Short, read-only CPU and RAM reference benchmark. JSON goes to stdout."""
import hashlib
import json
import os
import platform
import statistics
import subprocess
import time
from pathlib import Path

MIB = 1024**2

def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None

def command(*args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL,
                                       timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        return None

def main():
    size = 16*MIB
    source = bytearray(size)
    dest = bytearray(size)
    sha, copy = [], []
    for _ in range(3):
        start = time.perf_counter()
        for __ in range(16):
            hashlib.sha256(source).digest()
        sha.append(round(256/(time.perf_counter()-start), 2))
        start = time.perf_counter()
        for __ in range(32):
            dest[:] = source
        copy.append(round(512/(time.perf_counter()-start), 2))
    available = next((int(line.split()[1]) for line in
                      Path("/proc/meminfo").read_text().splitlines()
                      if line.startswith("MemAvailable:")), None)
    print(json.dumps({
        "kernel": platform.release(),
        "virtualization": command("systemd-detect-virt"),
        "machine": read("/sys/class/dmi/id/product_name"),
        "cpu_threads_visible": len(os.sched_getaffinity(0)),
        "ram_available_kib": available,
        "sha256_mib_per_s": {"samples":sha,"median":statistics.median(sha)},
        "memory_copy_mib_per_s": {"samples":copy,"median":statistics.median(copy)},
        "method": "3 samples; 256 MiB SHA256 and 512 MiB memory copies each, 32 MiB buffers",
        "disk_write_benchmark": False, "gpu_benchmark": False,
        "physical_qualification": False
    }, indent=2))

if __name__ == "__main__":
    main()
