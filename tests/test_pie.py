import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from tools import pie, pie_board


class PieTests(unittest.TestCase):
    def test_product(self):
        files = dict(pie.files())
        app = ET.fromstring(files[Path("AndroidManifest.xml")])
        self.assertEqual(
            app.find("uses-sdk").get(
                "{http://schemas.android.com/apk/res/android}targetSdkVersion"
            ),
            "28",
        )
        self.assertIsNone(app.find("queries"))
        self.assertIsNotNone(app.find("application/activity"))
        self.assertIn(Path("assets/profiles/decolibre.json"), files)
        self.assertNotIn(Path("Android.bp"), files)
        config = files[Path("decolibre9_arm.mk")].decode()
        for marker in (
            "ro.config.low_ram=true",
            "atv_base.mk",
            "DecoLibre9Home",
            "TvProvision",
        ):
            self.assertIn(marker, config)
        self.assertNotIn("vendor/google", config)
        self.assertNotIn("userdebug", (pie.ROOT / "tools/build_pie.sh").read_text())

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pie, "BASE", {}):
            dest = pie.stage(Path(tmp))
            self.assertEqual(dest, pie.stage(Path(tmp)))
            (dest / "Android.mk").write_text("local")
            with self.assertRaises(FileExistsError):
                pie.stage(Path(tmp))

    def test_wrong_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / next(iter(pie.BASE))
            first.parent.mkdir(parents=True)
            first.write_text("wrong tag")
            with self.assertRaises(ValueError):
                pie.stage(root)
            self.assertFalse((root / pie.TARGET).exists())

    def test_wrong_ir_chip(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "compatible").write_bytes(b"other\0")
            with self.assertRaises(ValueError):
                pie_board.render(Path(tmp))
