"""Private user checkpoints for KDE and VAIO profiles. No privileges, archives or commands."""
import base64
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

CONFIGS = ("kdeglobals", "plasmarc", "plasmashellrc",
           "plasma-org.kde.plasma.desktop-appletsrc", "kwinrc")
LIMIT = 2 * 1024 * 1024
MAX_RECORD = 18 * 1024 * 1024


def require(value, message):
    if not value:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "Chave JSON duplicada")
        result[name] = value
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def directory(path, create=False):
    """Reject symlinks in every component and shared writable locations."""
    require(path.is_absolute() and ".." not in path.parts, "Caminho inválido")
    for part in [*reversed(path.parents), path]:
        if not part.exists() and not part.is_symlink():
            if not create:
                return
            part.mkdir(mode=0o700)
        st = part.lstat()
        require(stat.S_ISDIR(st.st_mode), "Pasta ausente ou link simbólico")
        # System parents may include the sticky, root-owned /tmp in tests.
        sticky = st.st_uid == 0 and st.st_mode & stat.S_ISVTX
        require(st.st_uid in (0, os.getuid()) and (sticky or not st.st_mode & 0o022),
                "Pasta compartilhada ou proprietário inesperado")


def read_user_file(path, limit):
    directory(path.parent)
    try:
        st = path.lstat()
    except FileNotFoundError:
        return None
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.getuid()
            and not st.st_mode & 0o7022, "Arquivo irregular, compartilhado ou de outro usuário")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(fd)
        require(os.path.samestat(st, opened), "Arquivo mudou durante a abertura")
        data = handle.read(limit + 1)
        require(len(data) <= limit, "Arquivo maior que o limite")
    return data


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, data):
    directory(path.parent, create=True)
    if data is None:
        path.unlink(missing_ok=True)
    else:
        fd, name = tempfile.mkstemp(prefix=".vaio-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)
    sync_dir(path.parent)


class Recovery:
    def __init__(self, home=None):
        home = Path(home or Path.home())
        self.store = home/".local/state/vaio-rc7/checkpoints"
        cfg = home/".config"
        if home == Path.home():
            require(Path(os.environ.get("XDG_CONFIG_HOME") or cfg) == cfg,
                    "Diretório KDE personalizado. Use o backup manual.")
        self.paths = {name: cfg/name for name in CONFIGS}
        self.paths["profiles.toml"] = home/".local/share/vaio-gaming/profiles.toml"

    @contextlib.contextmanager
    def locked(self):
        directory(self.store, create=True)
        st = self.store.stat()
        require(st.st_uid == os.getuid() and not st.st_mode & 0o077,
                "A pasta de cópias deve ser privada")
        fd = os.open(self.store, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def capture(self):
        return {k: read_user_file(v, LIMIT) for k, v in self.paths.items()}

    def save(self, files):
        payload = {name: None if val is None else base64.b64encode(val).decode("ascii")
                   for name, val in files.items()}
        data = json.dumps({"schema": 1, "time_ns": time.time_ns(), "files": payload},
                          separators=(",", ":"), sort_keys=True).encode()
        key = digest(data)
        path = self.store/(key+".json")
        require(not path.exists() and not path.is_symlink(), "Cópia duplicada")
        replace(path, data)
        require(self.load(key) == files, "Falha ao conferir a cópia")
        return key

    def load(self, key):
        require(re.fullmatch("[0-9a-f]{64}", key), "Identificador inválido")
        data = read_user_file(self.store/(key+".json"), MAX_RECORD)
        require(data is not None and digest(data) == key, "Cópia ausente ou corrompida")
        record = json.loads(data, object_pairs_hook=unique_object)
        require(isinstance(record, dict) and set(record)=={"schema", "time_ns", "files"}
                and type(record["schema"]) is int and record["schema"] == 1
                and type(record["time_ns"]) is int and record["time_ns"] > 0
                and isinstance(record["files"], dict) and record["files"].keys() == self.paths.keys(),
                "Formato ou conjunto de arquivos incompatível")
        decoded = {}
        for name, val in record["files"].items():
            require(val is None or isinstance(val,str), "Conteúdo inválido")
            raw = None if val is None else base64.b64decode(val, validate=True)
            require(raw is None or len(raw) <= LIMIT, "Conteúdo grande demais")
            decoded[name] = raw
        return decoded

    def ids(self):
        directory(self.store)
        return sorted((p.stem for p in self.store.glob("*.json")
                       if re.fullmatch("[0-9a-f]{64}", p.stem)),
                      key=lambda key: (self.store/(key+".json")).lstat().st_mtime_ns, reverse=True)

    def select(self, prefix):
        require(re.fullmatch("[0-9a-f]{12,64}", prefix), "Informe 12 a 64 caracteres do ID")
        matches = [k for k in self.ids() if k.startswith(prefix)]
        require(len(matches)==1, "Identificador inexistente ou ambíguo")
        return matches[0]

    def backup(self):
        with self.locked():
            return self.save(self.capture())

    def restore(self, key, confirm):
        with self.locked():
            target = self.load(key)
            before = self.capture()
            changed = [k for k in target if before[k] != target[k]]
            if not changed or not confirm({k:target[k] is not None for k in changed}):
                return None
            require(self.capture() == before, "Configuração mudou. Tente novamente.")
            safety = self.save(before)
            touched = []
            try:
                for name in changed:
                    path = self.paths[name]
                    require(read_user_file(path,LIMIT)==before[name], "Outro aplicativo gravou no arquivo")
                    touched.append(name)
                    replace(path, target[name])
                require(self.capture() == target, "Falha na conferência após restauração")
            except Exception as cause:
                failures = []
                for name in reversed(touched):
                    try:
                        now = read_user_file(self.paths[name], LIMIT)
                        if now == target[name]:
                            replace(self.paths[name], before[name])
                        elif now != before[name]:
                            failures.append(name)
                    except (OSError,ValueError):
                        failures.append(name)
                info = "Reversão incompleta" if failures else "Gravações revertidas"
                raise RuntimeError(f"{info}. Cópia de segurança {safety}") from cause
            return safety

