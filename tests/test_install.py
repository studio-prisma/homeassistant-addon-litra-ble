"""Tests for the functions in scripts/install.sh and the systemd unit it renders.

The script is only sourced, never run: sourcing defines the functions and
changes nothing on the machine.
"""
import os
import shutil
import subprocess
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASH = shutil.which("bash")

# `id -u` is replaced, so the result does not depend on the accounts that exist
# on the machine running the tests.
FAKE_ID = '''
id() { case "${@: -1}" in root|toor) echo 0;; alice|bob) echo 1000;; *) return 1;; esac; }
'''


@unittest.skipUnless(BASH, "needs bash")
class InstallScriptTest(unittest.TestCase):
    def call(self, code, **env):
        full = {k: v for k, v in os.environ.items()
                if k not in ("SUDO_USER", "LITRA_RUN_USER")}
        full.update(env)
        return subprocess.run(
            [BASH, "-c", "source scripts/install.sh\n" + FAKE_ID + code],
            cwd=ROOT, env=full, capture_output=True, text=True, timeout=30)

    def test_service_user_is_the_sudo_user(self):
        proc = self.call("pick_run_user", SUDO_USER="alice")
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "alice"))

    def test_explicit_user_wins(self):
        proc = self.call("pick_run_user", SUDO_USER="root", LITRA_RUN_USER="bob")
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "bob"))

    def test_never_falls_back_to_root(self):
        for env in ({}, {"SUDO_USER": "root"}, {"SUDO_USER": "toor"},
                    {"LITRA_RUN_USER": "root", "SUDO_USER": "alice"},
                    {"SUDO_USER": "nosuchuser"}):
            proc = self.call("pick_run_user", **env)
            self.assertNotEqual(proc.returncode, 0, env)
            self.assertEqual(proc.stdout, "", env)
            self.assertTrue(proc.stderr, env)

    def test_refuses_a_repo_the_service_cannot_see(self):
        for path in ("/tmp/repo", "/var/tmp/repo"):
            self.assertNotEqual(self.call(f"check_repo_dir {path}").returncode, 0, path)
        for path in ("/home/alice/repo", "/opt/tmp/repo", "/tmpfoo"):
            self.assertEqual(self.call(f"check_repo_dir {path}").returncode, 0, path)

    def render(self):
        proc = self.call("render_unit alice '/home/alice/a&b/.venv' 'plugdev bluetooth'")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [line for line in proc.stdout.splitlines()
                if line and not line.startswith("#")]

    def test_rendered_unit_is_filled_in(self):
        unit = self.render()
        self.assertFalse([line for line in unit if "@" in line])
        self.assertIn("User=alice", unit)
        self.assertIn("SupplementaryGroups=plugdev bluetooth", unit)
        self.assertIn("ExecStart=/home/alice/a&b/.venv/bin/python -m litra_ble.bridge", unit)

    def test_rendered_unit_is_hardened(self):
        unit = self.render()
        for line in ("NoNewPrivileges=true", "ProtectSystem=strict",
                     "ProtectHome=read-only", "PrivateTmp=true",
                     "CacheDirectory=litra-mqtt"):
            self.assertIn(line, unit)

    def test_hardening_keeps_hidraw_and_dbus_reachable(self):
        for line in self.render():
            self.assertFalse(line.startswith(("PrivateDevices=", "DeviceAllow=",
                                              "DevicePolicy=", "PrivateNetwork=",
                                              "InaccessiblePaths=")), line)


if __name__ == "__main__":
    unittest.main()
