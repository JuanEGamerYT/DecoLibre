import json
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
            "go_defaults_common.mk",
            "atv_base.mk",
            "DecoLibre9Home",
            "TvProvision",
        ):
            self.assertIn(marker, config)
        self.assertNotIn("vendor/google", config)
        self.assertNotIn("userdebug", (pie.ROOT / "tools/build_pie.sh").read_text())

    def test_legacy_layout(self):
        files = dict(pie.files())
        product = files[Path("decolibre9_arm.mk")].decode()
        self.assertIn("PRODUCT_DEVICE := r329q_v81", product)
        self.assertIn("PRODUCT_FULL_TREBLE_OVERRIDE := false", product)
        board = files[Path("r329q_v81/BoardConfig.mk")].decode().splitlines()
        parts = json.loads((pie.ROOT / "boards/r329q-v8.1/reference.json").read_text())[
            "partitions"
        ]
        self.assertFalse(any(k.endswith("/vendor") for k in parts))
        (size,) = [
            v["sectors"] * 512 for k, v in parts.items() if k.endswith("/system")
        ]
        self.assertIn(f"BOARD_SYSTEMIMAGE_PARTITION_SIZE := {size}", board)
        self.assertIn("TARGET_COPY_OUT_VENDOR := system/vendor", board)
        self.assertIn("TARGET_USES_64_BIT_BINDER := true", board)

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
