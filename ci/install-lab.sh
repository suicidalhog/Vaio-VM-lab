#!/usr/bin/env bash
# Interactive installation lab: only an explicitly created disposable QCOW2 is attached.
set -euo pipefail
usage() { echo "Usage: $0 /path/to/VAIO.iso /path/to/SHA256SUMS /new/lab-dir [install|reboot]"; }
[[ $# -ge 3 && $# -le 4 ]] || { usage; exit 2; }
iso=$(realpath "$1"); sums=$(realpath "$2"); lab=$(realpath -m "$3"); mode=${4:-install}
[[ "$mode" == install || "$mode" == reboot ]] || { usage; exit 2; }
[[ -f "$iso" && -f "$sums" ]] || { echo "ISO/checksum missing"; exit 1; }
# Verify just the supplied ISO, not arbitrary paths from a checksum file.
hash=$(sha256sum "$iso" | cut -d' ' -f1)
grep -Fx "$hash  $(basename "$iso")" "$sums" >/dev/null || { echo "ISO checksum mismatch"; exit 1; }
for cmd in qemu-system-x86_64 qemu-img realpath; do command -v "$cmd" >/dev/null; done
fw=${OVMF_CODE:-/usr/share/OVMF/OVMF_CODE_4M.fd}
vars=${OVMF_VARS:-/usr/share/OVMF/OVMF_VARS_4M.fd}
[[ -f "$fw" && -f "$vars" ]] || { echo "Set OVMF_CODE and OVMF_VARS to matching firmware templates"; exit 1; }
if [[ "$mode" == install ]]; then
  mkdir -- "$lab" # refuse existing directory
  qemu-img create -f qcow2 "$lab/target.qcow2" 64G
  cp -- "$vars" "$lab/vars.fd"
  printf '%s\n' "$hash" > "$lab/iso.sha256"
else
  [[ -d "$lab" && ! -L "$lab/target.qcow2" && ! -L "$lab/vars.fd" && -f "$lab/target.qcow2" && -f "$lab/vars.fd" ]] || exit 1
  [[ $(cat "$lab/iso.sha256") == "$hash" ]] || { echo "Different ISO from original test"; exit 1; }
  # Reject external backing files and non-QCOW2 formats.
  qemu-img info --output=json "$lab/target.qcow2" | python3 -c 'import json,sys; i=json.load(sys.stdin); assert i["format"]=="qcow2" and not i.get("backing-filename")'
fi
# Match VAIO logical resources when host allows. Default is lighter for ordinary hosts.
cpus=${VAIO_VM_CPUS:-4}; ram=${VAIO_VM_RAM_MIB:-6144}
[[ "$cpus" =~ ^[0-9]+$ && "$ram" =~ ^[0-9]+$ ]] || exit 2
(( cpus >= 2 && cpus <= 16 && ram >= 4096 && ram <= 16384 )) || exit 2
accel=tcg; cpu=max
if [[ -r /dev/kvm && -w /dev/kvm ]]; then accel=kvm; cpu=host; fi
args=(-machine "q35,accel=$accel" -cpu "$cpu" -smp "$cpus" -m "$ram" -vga virtio -display gtk -serial "file:$lab/$mode-serial.txt" -monitor none -drive "if=pflash,format=raw,readonly=on,file=$fw" -drive "if=pflash,format=raw,file=$lab/vars.fd" -drive "file=$lab/target.qcow2,format=qcow2,if=virtio" -nic user,model=virtio-net-pci)
if [[ "$mode" == install ]]; then
  args+=(-drive "file=$iso,format=raw,media=cdrom,readonly=on" -boot once=d)
  echo "Install manually using ONLY the 64 GiB virtual disk. Shut down when complete."
else
  args+=(-boot c)
  echo "Boot without ISO; sign in and execute the post-install verifier."
fi
printf 'mode=%s\naccel=%s\ncpu=%s\nvcpus=%s\nram_mib=%s\niso_sha256=%s\n' "$mode" "$accel" "$cpu" "$cpus" "$ram" "$hash" > "$lab/$mode-config.txt"
exec qemu-system-x86_64 "${args[@]}"
