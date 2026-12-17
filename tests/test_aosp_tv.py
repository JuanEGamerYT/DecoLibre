import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import aosp_tv as tv


class ProductTests(unittest.TestCase):
    def test_complete_assets(self):
        inputs = {str(dest): src for src, dest in tv.inputs()}
        self.assertEqual(len(inputs), len(list(tv.inputs())))
        for src in (tv.ROOT / "android/res").rglob("*"):
            if src.is_file():
                self.assertIn(src, inputs.values())
        self.assertIn("assets/profiles/decolibre.json", inputs)
        self.assertIn("src/Home.java", inputs)
        self.assertIn("bootanimation.zip", inputs)
        self.assertFalse(
            any("local" in src.relative_to(tv.ROOT).parts for src in inputs.values())
        )

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tv, "check_tree"):
            root = Path(tmp).resolve()
            dest = tv.stage(root)
            self.assertEqual(dest, tv.stage(root))
            bp = dest / "Android.bp"
            bp.write_text("custom")
            with self.assertRaises(FileExistsError):
                tv.stage(root)
            self.assertEqual(bp.read_text(), "custom")

    def test_empty_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                tv.stage(root)
            self.assertFalse((root / tv.PRODUCT).exists())
