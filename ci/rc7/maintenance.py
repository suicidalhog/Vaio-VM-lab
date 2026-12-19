#!/usr/bin/env python3
"""VAIO Control Center: observable checks, explicit updates and per-user recovery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

from recovery import Recovery, require, directory

PIN = Path("/usr/share/vaio-rc7/payload.sha256")
FILE_COUNT = 44
DNF = ["/usr/bin/dnf5", "--refresh", "--setopt=*.pkg_gpgcheck=1",
       "--setopt=*.skip_if_unavailable=0", "--setopt=assumeyes=0"]
ENV = {"LANG":"C", "LC_ALL":"C", "PATH":"/usr/sbin:/usr/bin:/sbin:/bin"}


def command(*args):
    try:
        p = subprocess.run(args, timeout=12, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True, env=ENV)
        return p.stdout.strip() if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def trust(path, owner):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid == owner and st.st_nlink == 1
            and not st.st_mode & 0o6022 and st.st_size < 4*1024*1024, "Arquivo inseguro")
    return path.read_bytes()


def payload(root, owner=0, expected=None):
    try:
        if expected is None:
            directory(PIN.parent)
            expected = trust(PIN,0).decode("ascii").strip()
        directory(root)
        require(root.stat().st_uid == owner, "Proprietário inesperado")
        data = trust(root/"PAYLOAD.sha256",owner)
        require(hashlib.sha256(data).hexdigest() == expected, "Manifesto divergente")
        seen = set()
        for line in data.decode().splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9][A-Za-z0-9._-]*)",line)
            require(match and match[2] not in seen, "Lista inválida")
            seen.add(match[2])
            require(hashlib.sha256(trust(root/match[2],owner)).hexdigest() == match[1],
                    "Arquivo modificado")
        return len(seen) == FILE_COUNT and {p.name for p in root.iterdir()} == seen | {"PAYLOAD.sha256"}
    except (ValueError, OSError, UnicodeError):
        return False


def audit():
    root_type = command("findmnt","-n","-o","FSTYPE","/")
    sb = command("mokutil","--sb-state")
    return {
        "fedora_45": os_release(),
        "sistema_instalado": bool(root_type and root_type not in ("tmpfs","squashfs","overlay","erofs")
                                  and not Path("/run/initramfs/live").exists()),
        "uefi": Path("/sys/firmware/efi").is_dir(),
        "secure_boot": bool(sb and "SecureBoot enabled" in sb.splitlines()),
        "selinux_enforcing": command("getenforce") == "Enforcing",
        "firewall": command("systemctl","is-active","firewalld.service") == "active",
        "autenticacao_configurada": command("authselect","check") is not None,
        "kit_rc7_em_opt": payload(Path("/opt/vaio-gaming-kit")),
        "conta_de_laboratorio_ausente": not any(
            line.split(":",1)[0] in {"vaioqa","liveuser"} for line in Path("/etc/passwd").read_text().splitlines()),
        "usuario_comum": os.geteuid()!=0,
    }


def os_release():
    info = {k:v.strip('"') for k,v in (line.split("=",1) for line in
             Path("/etc/os-release").read_text().splitlines() if "=" in line)}
    return info.get("ID") == "fedora" and info.get("VERSION_ID") == "45"


def check_updates():
    code = subprocess.run(DNF + ["check-upgrade"], timeout=600).returncode
    require(code in (0,100), f"Consulta DNF5 falhou com código {code}")
    print("Há atualizações disponíveis." if code else "Nenhuma atualização disponível.")
    return code == 100


def confirm_restore(actions):
    print("Feche aplicativos que alteram essas configurações.")
    for name, present in actions.items():
        print("Repor" if present else "Remover para voltar ao estado ausente",name)
    return input("Uma cópia prévia será salva. Digite RESTAURAR para confirmar > ") == "RESTAURAR"


def upgrade(store):
    checks = audit()
    missing = [label for label,ok in checks.items() if not ok]
    require(not missing, "Atualização pelo painel bloqueada. Revise " + ", ".join(missing))
    if not check_updates():
        return
    print("Atualização do Fedora pelo DNF5. O ponto local cobre apenas KDE e o perfil do kit.")
    print("Confirme o backup externo do sistema e dos seus dados antes de continuar.")
    if input("Digite ATUALIZAR para abrir a revisão da transação no DNF5 > ") != "ATUALIZAR":
        print("Cancelado.")
        return
    key = store.backup()
    print("Cópia local conferida",key,flush=True)
    subprocess.run(["/usr/bin/sudo","--",*DNF,"upgrade"],check=True)
    print("DNF5 terminou. Confira a transação, reinicie pelo menu e repita o diagnóstico.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["audit","backup","list","restore","check","update"])
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    require(os.getuid() != 0 and os.geteuid() == os.getuid(), "Execute como usuário comum")
    os.umask(0o077)
    if args.action == "audit":
        checks = audit()
        print(json.dumps(checks,indent=2,ensure_ascii=False))
        print("Um resultado falso indica falha ou ausência de prova. Esse diagnóstico não certifica o sistema.")
        return 0 if all(checks.values()) else 1
    if args.action == "check":
        check_updates()
        return 0
    store = Recovery()
    if args.action == "backup":
        print("Cópia conferida",store.backup())
    elif args.action == "update":
        upgrade(store)
    else:
        keys = store.ids()
        if not keys:
            print("Nenhum ponto de restauração disponível.")
            return 1 if args.action == "restore" else 0
        for key in keys:
            t = (store.store/(key+".json")).lstat().st_mtime
            try:
                store.load(key)
                status = "íntegro"
            except (ValueError, OSError):
                status = "inválido"
            print(time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(t)),key[:12],status)
        if args.action == "restore":
            key = store.select(args.id or input("ID do ponto de restauração > ").strip())
            saved = store.restore(key,confirm_restore)
            if saved:
                print("Restauração conferida. Cópia anterior",saved)
                print("Encerre e abra a sessão para recarregar o KDE.")
            else:
                print("Nenhum arquivo alterado.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,EOFError) as exc:
        print("Operação interrompida.",exc,file=sys.stderr)
        sys.exit(2)
