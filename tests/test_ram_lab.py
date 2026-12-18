import gzip
import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import ram_lab, ram_sd


class LabTests(unittest.TestCase):
    def test_unexpected_version(self):
        with self.assertRaises(ValueError):
            ram_lab.audio(b"unknown")

    def test_labdata(self):
        rc = (ram_lab.LAB / "init.rk30board.rc").read_text()
        self.assertIn("mount ext4 /dev/block/by-name/dl9labdata /data ", rc)
        for word in ("mmcblk", "userdata", "format", "mount_all", "permissive"):
            self.assertNotIn(
                word, "\n".join(l for l in rc.splitlines() if not l.startswith("#"))
            )
        self.assertIn("androidboot.bootdevice=30000000.dwmmc", ram_sd.CONFIG)
        self.assertNotIn("30020000", ram_sd.CONFIG)

    @unittest.skipUnless(shutil.which("cpio"), "Requires cpio")
    def test_rd(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "init").write_bytes(b"\x7fELF")
            (root / "vendor").symlink_to("/system/vendor")
            (root / "verity_key").write_bytes(b"testkey")
            shutil.copyfile(
                ram_lab.LAB / "init.rk30board.rc", root / "init.rk30board.rc"
            )
            data = subprocess.run(
                ["cpio", "--quiet", "-o", "-H", "newc"],
                cwd=root,
                input=b"init\nvendor\nverity_key\ninit.rk30board.rc\n",
                capture_output=True,
                check=True,
            ).stdout
            rd = root / "ramdisk"
            rd.write_bytes(gzip.compress(data))
            with self.assertRaises(ValueError):
                ram_sd.ramdisk(rd)
            with patch.object(
                ram_sd, "KEY_SHA", hashlib.sha256(b"testkey").hexdigest()
            ):
                self.assertEqual(ram_sd.ramdisk(rd), b"testkey")
                rd.write_bytes(gzip.compress(data[:160]))
                with self.assertRaises(ValueError):
                    ram_sd.ramdisk(rd)

    @unittest.skipUnless(shutil.which("cc"), "Requires cc")
    def test_hdmi(self):
        harness = (Path(__file__).parent / "ram_audio.c").resolve()
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "test"
            subprocess.run(
                ["cc", "-Wall", "-Werror", harness, "-o", binary], check=True
            )
            subprocess.run([binary], check=True)
