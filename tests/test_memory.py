import unittest

from tools import aurora


class AuroraMemoryTest(unittest.TestCase):
    def test_only_compressed_ram(self):
        rc = (aurora.SRC / "memory.rc").read_text()
        self.assertIn("trigger dl-zram-${persist.sys.dl.zram:-256}", rc)
        self.assertEqual(rc.count("swapon_all"), 4)
        self.assertNotIn("on property:", rc)
        mk = (aurora.SRC / "aurora.mk").read_text()
        for size in (256, 512, 1024, 2048):
            name = f"fstab.dl{size}"
            self.assertIn(f"on dl-zram-{size}\n    swapon_all /system/etc/{name}", rc)
            self.assertIn(f":system/etc/{name}", mk)
            self.assertEqual((aurora.SRC / name).read_text().split(),
                             ["/dev/block/zram0", "none", "swap", "defaults",
                              f"zramsize={size * 1024 * 1024}"])

    def test_policy_and_selector(self):
        contexts = (aurora.SRC / "file_contexts").read_text().splitlines()
        self.assertEqual([x.split() for x in contexts if "swap_block_device" in x],
                         [["/dev/block/zram0", "u:object_r:swap_block_device:s0"]])
        self.assertNotIn("ram_device", (aurora.SRC / "aurora.te").read_text())
        ui = (aurora.SRC / "AuroraMemory.java").read_text()
        self.assertIn('KEY = "persist.sys.dl.zram"', ui)
        self.assertIn('{"256", "512", "1024", "2048", "0"}', ui)
