"""Unprivileged regression tests: temporary HOME only; no real DNF or sudo."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import maintenance as m
import recovery as r


class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="vaio-rc7-test-")
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.store = r.Recovery(self.home)
        self.a = self.store.paths["kdeglobals"]
        self.b = self.store.paths["kwinrc"]
        self.a.parent.mkdir(mode=0o700)

    def put(self, p, data):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def test_empty(self):
        self.assertEqual(self.store.ids(), [])
        key = self.store.backup()
        self.assertTrue(all(v is None for v in self.store.load(key).values()))
        self.assertEqual(self.store.select(key[:12]), key)

    def test_restore_present_and_absent(self):
        self.put(self.a, b"old")
        key = self.store.backup()
        self.put(self.a, b"new")
        self.put(self.b, b"created later")
        safety = self.store.restore(key, lambda changes: changes == {"kdeglobals": True, "kwinrc": False})
        self.assertEqual(self.a.read_bytes(), b"old")
        self.assertFalse(self.b.exists())
        self.assertEqual(self.store.load(safety)["kwinrc"], b"created later")
        self.assertEqual(self.store.load(safety)["kdeglobals"], b"new")
        self.assertEqual(self.store.store.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.store.store/(key+".json")).stat().st_mode & 0o777, 0o600)

    def test_cancel(self):
        key = self.store.backup()
        self.put(self.a, b"keep")
        self.assertIsNone(self.store.restore(key, lambda _: False))
        self.assertEqual(self.a.read_bytes(), b"keep")
        self.assertEqual(self.store.ids(), [key])

    def test_unchanged_never_prompts(self):
        key = self.store.backup()
        self.assertIsNone(self.store.restore(key, lambda _: self.fail("unexpected confirmation")))

    def test_corrupted_checkpoint_no_mutation(self):
        key = self.store.backup()
        (self.store.store/(key+".json")).write_text("{}")
        self.put(self.a, b"keep")
        with self.assertRaises(ValueError):
            self.store.restore(key, lambda _: self.fail("unexpected confirmation"))
        self.assertEqual(self.a.read_bytes(), b"keep")

    def raw_record(self, data):
        self.store.backup()
        key = r.digest(data)
        (self.store.store/(key+".json")).write_bytes(data)
        return key

    def test_reject_boolean_schema(self):
        record = {"schema": True, "time_ns": 1,
                  "files": dict.fromkeys(self.store.paths)}
        key = self.raw_record(json.dumps(record).encode())
        with self.assertRaises(ValueError):
            self.store.load(key)

    def test_reject_duplicate_json_keys(self):
        files = json.dumps(dict.fromkeys(self.store.paths))
        key = self.raw_record(('{"schema":0,"schema":1,"time_ns":1,"files":'+files+'}').encode())
        with self.assertRaises(ValueError):
            self.store.load(key)

    def test_bad_id(self):
        for invalid in ("../x", "X"*64, "", "a"*65):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.store.load(invalid)

    def test_symlink_file(self):
        victim = self.home/"victim"
        victim.write_bytes(b"private")
        self.a.symlink_to(victim)
        with self.assertRaises(ValueError):
            self.store.backup()
        self.assertEqual(victim.read_bytes(), b"private")

    def test_symlink_dir(self):
        self.a.parent.rmdir()
        elsewhere = self.home/"elsewhere"
        elsewhere.mkdir()
        self.a.parent.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.store.backup()

    def test_hardlink(self):
        victim = self.home/"victim"
        victim.write_bytes(b"private")
        os.link(victim, self.a)
        with self.assertRaises(ValueError):
            self.store.backup()

    def test_fifo(self):
        os.mkfifo(self.a)
        with self.assertRaises(ValueError):
            self.store.backup()

    def test_shared_writable(self):
        self.put(self.a, b"x")
        self.a.chmod(0o666)
        with self.assertRaises(ValueError):
            self.store.backup()

    def test_oversize(self):
        self.put(self.a, b"x"*(r.LIMIT+1))
        with self.assertRaises(ValueError):
            self.store.backup()

    def test_concurrent_confirmation_change(self):
        self.put(self.a, b"old")
        key = self.store.backup()
        self.put(self.a, b"new")
        def confirm(_):
            self.put(self.a, b"changed independently")
            return True
        with self.assertRaisesRegex(ValueError, "Configuração mudou"):
            self.store.restore(key, confirm)
        self.assertEqual(self.a.read_bytes(), b"changed independently")

    def test_lock_contention(self):
        with self.store.locked():
            with self.assertRaises(BlockingIOError):
                self.store.backup()

    def test_rollback_after_second_write_failure(self):
        self.put(self.a, b"old-a")
        self.put(self.b, b"old-b")
        key = self.store.backup()
        self.put(self.a, b"new-a")
        self.put(self.b, b"new-b")
        real = r.replace
        def fail(p, value):
            if p == self.b and value == b"old-b":
                raise OSError("injected write error")
            return real(p, value)
        with patch.object(r, "replace", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "Gravações revertidas"):
                self.store.restore(key, lambda _: True)
        self.assertEqual(self.a.read_bytes(), b"new-a")
        self.assertEqual(self.b.read_bytes(), b"new-b")
        latest = self.store.ids()[0]
        self.assertEqual(self.store.load(latest)["kwinrc"], b"new-b")

    def test_rollback_preserves_independent_change(self):
        self.put(self.a, b"old-a")
        self.put(self.b, b"old-b")
        key = self.store.backup()
        self.put(self.a, b"new-a")
        self.put(self.b, b"new-b")
        real = r.replace
        def change(p, value):
            if p == self.b and value == b"old-b":
                self.put(self.a, b"external change")
                raise OSError("injected write error")
            return real(p, value)
        with patch.object(r, "replace", side_effect=change):
            with self.assertRaisesRegex(RuntimeError, "Reversão incompleta"):
                self.store.restore(key, lambda _: True)
        self.assertEqual(self.a.read_bytes(), b"external change")
        self.assertEqual(self.b.read_bytes(), b"new-b")


class Maintenance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="vaio-rc7-payload-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        lines = []
        for n in range(m.FILE_COUNT):
            path = self.root/f"file{n}.txt"
            data = str(n).encode()
            path.write_bytes(data)
            lines.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
        data = "".join(lines).encode()
        (self.root/"PAYLOAD.sha256").write_bytes(data)
        self.expected = hashlib.sha256(data).hexdigest()

    def payload(self):
        return m.payload(self.root, owner=os.getuid(), expected=self.expected)

    def test_valid(self):
        self.assertTrue(self.payload())

    def test_modified(self):
        (self.root/"file0.txt").write_bytes(b"tampered")
        self.assertFalse(self.payload())

    def test_extra_file(self):
        (self.root/"unexpected").touch()
        self.assertFalse(self.payload())

    def test_manifest_modified(self):
        (self.root/"PAYLOAD.sha256").write_bytes(b"tampered")
        self.assertFalse(self.payload())

    def test_manifest_symlink(self):
        p = self.root/"PAYLOAD.sha256"
        p.rename(self.root/"original")
        p.symlink_to(self.root/"original")
        self.assertFalse(self.payload())

    def test_dnf_check_exit_codes(self):
        for code, expected in ((0,False),(100,True)):
            with self.subTest(code=code), patch.object(m.subprocess,"run",return_value=subprocess.CompletedProcess([],code)) as run:
                self.assertIs(m.check_updates(),expected)
                self.assertEqual(run.call_args.args[0][-1],"check-upgrade")
        with patch.object(m.subprocess,"run",return_value=subprocess.CompletedProcess([],1)), self.assertRaises(ValueError):
            m.check_updates()

    def test_update_blocked_before_dnf(self):
        with patch.object(m,"audit",return_value={"selinux":False}), patch.object(m,"check_updates") as dnf, self.assertRaises(ValueError):
            m.upgrade(None)
        dnf.assert_not_called()

    def test_update_cancelled(self):
        with patch.object(m,"audit",return_value={"ok":True}), patch.object(m,"check_updates",return_value=True), patch("builtins.input",return_value="CANCELAR"), patch.object(m.subprocess,"run") as run:
            m.upgrade(None)
        run.assert_not_called()

    def test_update_requires_checkpoint_before_sudo(self):
        class Store:
            def backup(self):
                raise RuntimeError("backup failed")
        with patch.object(m,"audit",return_value={"ok":True}), patch.object(m,"check_updates",return_value=True), patch("builtins.input",return_value="ATUALIZAR"), patch.object(m.subprocess,"run") as run, self.assertRaises(RuntimeError):
            m.upgrade(Store())
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
