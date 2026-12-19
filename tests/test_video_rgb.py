from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tools import video_rgb as rgb


class SoftwareVideo(TestCase):
    def test_scope(self):
        hdr = "case OMX_COLOR_FormatYUV420Planar16: halFormat = HAL_PIXEL_FORMAT_YV12;"
        source = rgb.ANCHOR + hdr + rgb.RESET
        changed = rgb.patch(source)
        self.assertIn(hdr, changed)
        self.assertIn('property_get_bool("ro.decolibre.rgb565", false)', changed)
        self.assertIn("delete mConverter;\n    mConverter = NULL;", changed)
        for bad in ("", changed, source * 2):
            with self.assertRaises(ValueError):
                rgb.patch(bad)

    def test_clean_lab_only(self):
        with TemporaryDirectory() as tmp:
            tree = Path(tmp)
            src, mk = tree / rgb.FILE, tree / rgb.PRODUCT
            for f in (src, mk):
                f.parent.mkdir(parents=True)
            src.write_text(rgb.ANCHOR + rgb.RESET)
            mk.write_text("gralloc.default ro.hardware.egl=swiftshader hdmi_cec.rk30board")
            with self.assertRaises(ValueError):
                rgb.stage(tree)
            self.assertNotIn(rgb.PROP, mk.read_text())
            with patch.object(rgb, 'SHA', sha256(src.read_bytes()).hexdigest()):
                rgb.stage(tree)
                with self.assertRaises(ValueError):
                    rgb.stage(tree)
            self.assertEqual(mk.read_text().count(rgb.PROP), 1)
