import struct
import unittest

from tools.sd_diag import build


class Diagnostics(unittest.TestCase):
    def test_new_partition_preserves_loader(self):
        seed = bytearray(16 * build.MIB)
        seed[510:512] = b"\x55\xaa"
        seed[32768:32773] = b"stage"
        data = build.prefix(seed)
        self.assertEqual(data[512:], seed[512:])
        self.assertEqual(data[446], 128)
        self.assertEqual(data[450], 14)
        self.assertEqual(struct.unpack_from("<II", data, 454), (32768, 131072))
        self.assertEqual(data[462:510], bytes(48))

    def test_no_missing_header(self):
        with self.assertRaises(ValueError):
            build.prefix(b"")
        with self.assertRaises(ValueError):
            build.prefix(bytes(16 * build.MIB))

    def test_write_scope(self):
        script = (build.HERE / "boot.cmd").read_text()
        self.assertNotIn("saveenv", script)
        writes = [
            x.strip() for x in script.splitlines() if x.strip().startswith("fatwrite")
        ]
        self.assertEqual(len(writes), 3)
        for line in writes:
            self.assertTrue(
                line.startswith("fatwrite mmc ${devnum}:${distro_bootpart} ")
            )
        init = (build.HERE / "init").read_text()
        self.assertLess(init.index("device/type"), init.index("mount -t vfat"))
        self.assertLess(init.index("DL9-DIAG-R329Q-V1"), init.index("remount,rw"))
