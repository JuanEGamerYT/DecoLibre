import json
import struct
import unittest
import zipfile
from tools.check import ROOT


class Assets(unittest.TestCase):
    def test_animation(self):
        with zipfile.ZipFile(ROOT / "system/media/bootanimation.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read("desc.txt").splitlines()[0], b"640 180 20")
            self.assertEqual(len(z.infolist()), 42)
            for info in z.infolist():
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                if info.filename.endswith(".png"):
                    self.assertEqual(struct.unpack(">II", z.read(info)[16:24]), (640, 180))

    def test_brand(self):
        profile = json.loads((ROOT / "profiles/decolibre.json").read_text())
        self.assertEqual(profile["name"], "DecoLibre")
        banner = ROOT / "android/res/drawable-xhdpi/deco_banner.png"
        self.assertEqual(struct.unpack(">II", banner.read_bytes()[16:24]), (320, 180))
