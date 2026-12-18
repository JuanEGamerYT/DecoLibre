import tempfile
import unittest
from pathlib import Path

from tools import ram_sd


class SDTest(unittest.TestCase):
    def test_verity_offsets(self):
        for data, tree in [(128, 1), (129, 3), (16384, 129), (16385, 132)]:
            self.assertEqual(ram_sd.metadata_block(data), data + tree)

    def test_layout_and_readback(self):
        self.assertEqual(ram_sd.SYSTEM_START - ram_sd.BOOT_START, 96 << 20)
        self.assertLess(ram_sd.SYSTEM_START + ram_sd.SYSTEM, ram_sd.DISK_SIZE)
        with tempfile.TemporaryDirectory() as d:
            payload = Path(d) / "test"
            payload.write_bytes(b"abc")
            with (Path(d) / "disk").open("w+b") as f:
                f.write(b"1234567")
                self.assertEqual(ram_sd.copy_at(f, payload, 2), ram_sd.sha(payload))
                f.seek(0)
                self.assertEqual(f.read(), b"12abc67")
