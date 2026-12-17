import io
import tarfile
import tempfile
import unittest
from pathlib import Path

from tools import r329q_capture as capture
from tools import r329q_lab as lab


class BoardLabTests(unittest.TestCase):
    def test_big_endian(self):
        self.assertEqual(lab.cells(bytes.fromhex("0000000100000100")), (1, 256))
        for invalid in (b"", b"123", bytes(484)):
            with self.assertRaises(ValueError):
                lab.cells(invalid)

    def test_capture_scope(self):
        props = capture.properties()
        self.assertEqual(len(props), 45)
        self.assertIn("compatible", props)
        self.assertEqual(sum("ir_key" in name for name in props), 18)
        self.assertTrue(
            all(not Path(p).is_absolute() and ".." not in Path(p).parts for p in props)
        )

    def test_untrusted_archive(self):
        for name, kind, size in [
            ("../escape", tarfile.REGTYPE, 4),
            ("compatible", tarfile.SYMTYPE, 0),
            ("compatible", tarfile.REGTYPE, 481),
            ("serial-number", tarfile.REGTYPE, 4),
        ]:
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as archive:
                member = tarfile.TarInfo(name)
                member.type, member.size = kind, size
                archive.addfile(member, io.BytesIO(bytes(size)))
            with tempfile.TemporaryDirectory() as root:
                out = Path(root) / "capture"
                out.mkdir()
                with self.assertRaisesRegex(ValueError, "archivo recibido"):
                    capture.unpack(buf.getvalue(), out)
                self.assertEqual(list(Path(root).rglob("*")), [out])

    def test_wrong_board(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "compatible").write_bytes(b"unknown\0")
            with self.assertRaisesRegex(ValueError, "compatible"):
                lab.render(Path(root))

    def test_rockchip_crc(self):
        import struct

        from tools.r329q_pack import check_kernel, crc_rockchip

        self.assertEqual(crc_rockchip(b"123456789"), 0x889A9615)
        source = bytes(36) + bytes.fromhex("18286f01") + bytes(8)
        image = (
            struct.pack("<4sI", b"KRNL", len(source))
            + source
            + struct.pack("<I", crc_rockchip(source))
        )
        check_kernel(image, source)
        for pos in (0, 4, 8, -1):
            damaged = bytearray(image)
            damaged[pos] ^= 1
            with self.assertRaises(ValueError):
                check_kernel(damaged, source)
