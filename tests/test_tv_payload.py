import gzip
import hashlib
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import lab_payload as payload
from tools import ram_lab, ram_sd, tv_apps, tvstock


class TV(unittest.TestCase):
    def test_lab_archive(self):
        rc = (ram_lab.LAB / "init.rk30board.rc").read_bytes()
        entries = {
            "init": b"\x7fELF",
            "init.rk30board.rc": rc,
            "vendor": b"/system/vendor",
            "verity_key": b"key",
            "TRAILER!!!": b"",
        }
        raw = b"".join(
            payload.record(k, v, n) for n, (k, v) in enumerate(entries.items())
        )
        with self.assertRaises(ValueError):
            payload.assemble(raw, rc, {"vendor": None}, True)
        with self.assertRaises(ValueError):
            payload.assemble(raw + b"second", rc, {}, True)
        with self.assertRaises(ValueError):
            payload.assemble(raw, b"other", {}, True)
        extras = {"lib": None, "lib/modules": None, "lib/modules/ssv6x5x.ko": b"test"}
        with (
            TemporaryDirectory() as d,
            patch.object(ram_sd, "KEY_SHA", hashlib.sha256(b"key").hexdigest()),
        ):
            path = Path(d) / "lab"
            path.write_bytes(gzip.compress(payload.assemble(raw, rc, extras, True)))
            self.assertEqual(ram_sd.ramdisk(path, extras, True), b"key")
            with self.assertRaises(ValueError):
                ram_sd.ramdisk(path, extras, False)

    def test_codecs(self):
        includes = [
            element.get("href")
            for element in ET.parse(ram_lab.LAB / "media_codecs.xml").findall("Include")
        ]
        self.assertEqual(
            includes, ["media_codecs_google_audio.xml", "media_codecs_google_video.xml"]
        )
        product = (ram_lab.LAB / "ram.mk").read_text()
        for name in ["media_codecs.xml", *includes]:
            self.assertIn(":system/vendor/etc/" + name, product)

    def test_radio(self):
        self.assertIn(b"hw_cap_5ghz = off", payload.WIFI_CFG)
        self.assertNotIn(b"ignore_firmware_version", payload.WIFI_CFG)
        with TemporaryDirectory() as d:
            path = Path(d) / "kernel"
            path.write_bytes(b"other")
            with self.assertRaises(ValueError):
                payload.radio_files(path.parent, path)

    def test_receiver(self):
        path = ram_lab.LAB / "110b0030_pwm.kl"
        rows = [
            s.split() for s in path.read_text().splitlines() if s.startswith("key ")
        ]
        labels = {int(n): label for _, n, label in rows}
        self.assertEqual(len(labels), len(rows))
        self.assertEqual(
            [labels[n] for n in [103, 108, 105, 106, 232, 158, 102]],
            [
                "DPAD_UP",
                "DPAD_DOWN",
                "DPAD_LEFT",
                "DPAD_RIGHT",
                "DPAD_CENTER",
                "BACK",
                "HOME",
            ],
        )

    def test_wrong_signature_sdk_and_package(self):
        name = "com.netflix.ninja"
        xml = '    A: package="com.netflix.ninja"\n    A: android:versionCode(0x0101021b)=(type 0x10)0x33\n      A: android:minSdkVersion(0x0101020c)=(type 0x10)0x1c'
        cert = "Signer #1 certificate SHA-256 digest: " + tv_apps.PINS[name]

        def read(data, sign):
            with patch("subprocess.check_output", side_effect=[data, sign]):
                return tv_apps.inspect_apk(Path(__file__), [name], tv_apps.PINS)

        self.assertEqual(read(xml, cert), (name, 51, ""))
        for data, sign in [
            (xml.replace(name, "wrong"), cert),
            (xml.replace("0x1c", "0x1d"), cert),
            (xml, cert[:-1]),
            (xml, cert + "\n" + cert),
        ]:
            with self.assertRaises(ValueError):
                read(data, sign)

    def test_reject_wrong_arch_and_missing_base(self):
        for member, split in [
            ("lib/arm64-v8a/lib.so", ""),
            ("classes.dex", "config.es"),
        ]:
            with TemporaryDirectory() as d:
                root = Path(d)
                with zipfile.ZipFile(root / "sample.apk", "w") as z:
                    z.writestr(member, b"x")
                with (
                    patch.object(
                        tv_apps,
                        "inspect_apk",
                        return_value=("com.netflix.ninja", 99, split),
                    ),
                    self.assertRaises(ValueError),
                ):
                    tv_apps.stage(root, "netflix", root / "tree", tv_apps.PINS)

    def test_no_unrecognized_archive(self):
        with self.assertRaises(ValueError):
            tvstock.inspect(Path(__file__))
