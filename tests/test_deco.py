import copy
import json
import unittest
from unittest.mock import patch

from tools import deco


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.ref = json.loads(deco.REFERENCE.read_text())
        self.current = copy.deepcopy(self.ref)

    def test_reference(self):
        self.assertEqual(deco.compare(self.ref, self.current), {})
        self.assertEqual(len(self.ref["partitions"]), 14)
        self.assertEqual(len(self.ref["sha256"]), 60)
        for digest in self.ref["sha256"].values():
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
        end = 0
        for part in sorted(self.ref["partitions"].values(), key=lambda x: x["start"]):
            self.assertGreaterEqual(part["start"], end)
            end = part["start"] + part["sectors"]
        self.assertEqual(end, int(self.ref["properties"]["mmcblk0_sectors"]))

    def test_detect_changes(self):
        first = next(iter(self.current["sha256"]))
        self.current["sha256"].pop(first)
        self.current["properties"]["kernel"] = "otro"
        self.current["unreadable"].append("/ejemplo")
        self.current["partitions"] = {}
        self.assertEqual(deco.compare(self.ref, self.current), {
            first: "ausente o ilegible", "kernel": "diferente",
            "/ejemplo": "lectura incompleta", "partitions": "sin evidencia suficiente"})

    def test_endpoint(self):
        self.assertEqual(deco.target("192.168.0.10"), "192.168.0.10:5555")
        self.assertEqual(deco.target("10.0.0.9:38381"), "10.0.0.9:38381")
        for invalid in ("8.8.8.8", "localhost", "10.0.0.1:0", "10.0.0.1:65536", "10.0.0.0/24"):
            with self.assertRaises(ValueError):
                deco.target(invalid)

    def test_selection(self):
        with patch.object(deco, "shell", side_effect=[
            "/system/lib/hw/hdmi_cec.rk30board.so\n/data/private.so\n/system/lib/libmpp.so;cmd",
            "ir_key1\nir_key1/../bad"]):
            self.assertEqual(len(deco.candidates("test")), 3)

    def test_profile_transfer(self):
        profile = deco.ROOT / "profiles/kanji.json"
        with patch.object(deco, "shell", return_value="package:base.apk"), \
             patch.object(deco, "adb", side_effect=[b"", profile.read_bytes()]) as send:
            deco.deliver("test", profile)
            self.assertEqual(send.call_args_list[0].args[1], "push")
            self.assertTrue(send.call_args_list[0].args[-1].startswith("/sdcard/Download/"))
        with patch.object(deco, "shell", return_value=""), patch.object(deco, "adb") as send:
            with self.assertRaises(ValueError):
                deco.deliver("test", profile)
            send.assert_not_called()

    def test_runtime(self):
        mounts = "\n".join(
            f"/dev/block/platform/30020000.rksdmmc/by-name/{name} /{dest} ext4 rw 0 0"
            for name, dest in [("system","system"), ("userdata","data"), ("cache","cache")])
        devices = "MMC /sys/devices/30020000.rksdmmc/mmc_host/mmc0/mmc0:0001"
        deco.verify_mounts(mounts, devices)
        with self.assertRaises(ValueError):
            deco.verify_mounts(mounts, devices + "\nSD /sys/devices/30000000.rksdmmc/mmc_host/mmc1")
        with self.assertRaises(ValueError):
            deco.verify_mounts(mounts.replace("30020000", "30000000"), devices)
