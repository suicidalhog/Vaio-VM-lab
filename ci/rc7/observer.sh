#!/usr/bin/bash
# Runs exclusively on the installer lab's disposable, network-free overlay.
set -euo pipefail
[[ $EUID == 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(systemd-detect-virt) =~ ^(kvm|qemu)$ ]]
[[ $(findmnt -n -o FSTYPE /) != overlay && -d /sys/firmware/efi ]]
exec >/dev/ttyS0 2>&1
trap 'echo "RC7:ERROR_LINE=$LINENO"' ERR
echo "RC7:BOOT=$(cat /proc/sys/kernel/random/boot_id)"
echo "RC7:SELINUX=$(getenforce)"
echo "RC7:FIREWALL=$(systemctl is-active firewalld.service || :)"
echo "RC7:ROOT_STATUS=$(LC_ALL=C passwd -S root | cut -d' ' -f2)"
echo "RC7:USER_STATUS=$(LC_ALL=C passwd -S vaioqa | cut -d' ' -f2)"
[[ "$(id -u vaioqa)" -ge 1000 ]]
groups=$(id -nG vaioqa)
[[ " $groups " != *" wheel "* ]]
if runuser -u vaioqa -- test -w /etc/shadow; then exit 1; fi
if runuser -u vaioqa -- test -w /opt/vaio-gaming-kit; then exit 1; fi
echo RC7:PRIVILEGES=ordinary
[[ ! -e /etc/plasmalogin.conf.d/99-vaioqa.conf ]]
cd /opt/vaio-gaming-kit
echo '7689c93a08a0fd9d788fab247aac9bc17e5504d4c7982a54e55963e64d980455  PAYLOAD.sha256' | sha256sum --check --status
sha256sum --check --status PAYLOAD.sha256
[[ -z $(find . \( ! -user root -o -perm /6022 -o -type l \) -print -quit) ]]
echo RC7:KIT=ok
systemctl is-active --quiet display-manager.service
# A local greeter must exist, with no active session for this account.
for i in $(seq 1 145); do
    seat=$(loginctl show-seat seat0 -p ActiveSession --value || :)
    if [[ -n "$seat" && $(loginctl show-session "$seat" -p Name --value || :) == plasmalogin ]] &&
       [[ $(loginctl show-session "$seat" -p Remote --value || :) == no ]] &&
       pgrep -u plasmalogin -f 'plasma-login-greeter' >/dev/null; then
        echo RC7:GREETER=present
        break
    fi
    if (( i == 145 )); then echo RC7:GREETER=missing; exit 1; fi
    sleep 1
done
uid=$(id -u vaioqa)
[[ -z "$(loginctl show-user "$uid" -p Display --value 2>/dev/null || :)" ]]
echo RC7:READY=yes
for i in $(seq 1 150); do
    flag="/run/user/$uid/vaioqa-session-done"
    if [[ -f "$flag" && ! -L "$flag" && $(stat -c %u "$flag") == "$uid" ]]; then
        session=$(loginctl show-user "$uid" -p Display --value)
        [[ -n "$session" ]]
        details() { loginctl show-session "$session" -p "$1" --value; }
        [[ $(details Active) == yes && $(details Type) == wayland && $(details Remote) == no ]]
        [[ $(details Name) == vaioqa ]]
        service=$(details Service)
        echo "RC7:SERVICE=$service"
        [[ "$service" == plasmalogin || "$service" == plasmalogin-password ]]
        pgrep -u "$uid" -x plasmashell >/dev/null
        pgrep -u "$uid" -x kwin_wayland >/dev/null
        read -r round < "$flag"
        [[ $round == 1 || $round == 2 ]]
        echo "RC7:DESKTOP=$round"
        sync
        echo "RC7:OFF=$round"
        systemctl --no-block poweroff
        exit 0
    fi
    sleep 2
done
echo RC7:TIMEOUT=session
exit 1
