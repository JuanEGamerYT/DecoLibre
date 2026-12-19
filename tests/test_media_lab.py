import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from tools import media_lab, stage_mpp


class MediaTests(unittest.TestCase):
    def test_mpp_selection_is_specific(self):
        source = '"rk3228"\n' + stage_mpp.MATCH + '    return NULL;\n}\n'
        fixed = stage_mpp.adjust(source)
        self.assertIn('!strcmp(soc_name, "rockchip,rk3228a-box rockchip,rk3229")', fixed)
        for invalid in (fixed, "", source * 2):
            with self.assertRaises(ValueError):
                stage_mpp.adjust(invalid)

    def test_reject_unknown_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "mpp.tar.gz"
            archive.write_bytes(b"unknown")
            with patch.object(stage_mpp, "ROOT", root), self.assertRaises(ValueError):
                stage_mpp.stage(archive)
            self.assertEqual(list((root / "local").iterdir()), [])

    def test_no_permissions(self):
        manifest = ElementTree.parse(Path(__file__).resolve().parents[1] /
                                     "media-lab/AndroidManifest.xml")
        self.assertEqual(manifest.findall("uses-permission"), [])

    def test_trace_does_not_change_calls(self):
        loader = """#include <log/log.h>
int error = hw_get_module(HWC_HARDWARE_MODULE_ID, &module);
            error = hw_get_module(GRALLOC_HARDWARE_MODULE_ID, &module);
        int error = framebuffer_open(module, &device);
        int error = module->methods->open(module, HWC_HARDWARE_COMPOSER, &device);
"""
        traced = media_lab.instrument(loader)
        self.assertEqual(traced.count("DLMedia "), 7)
        self.assertIn("if (!error && device)", traced)
        self.assertIn("gralloc module=%s", traced)
        self.assertEqual([x for x in traced.splitlines() if "DLMedia" not in x],
                         loader.splitlines())
        with self.assertRaises(ValueError):
            media_lab.instrument(loader * 2)

        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            product = tree / media_lab.PRODUCT
            header = tree / media_lab.LOADER
            hal = tree / media_lab.DRM
            for p in (product.parent, header.parent, hal):
                p.mkdir(parents=True)
            header.write_text(loader)
            product.write_text("gralloc.default\nro.hardware.egl=swiftshader\n")
            with self.assertRaises(ValueError):
                media_lab.stage(tree)
            self.assertNotIn(media_lab.SERVICE, product.read_text())
            (hal / "Android.mk").write_text(
                f"LOCAL_MODULE := {media_lab.SERVICE}\nLOCAL_MODULE := {media_lab.IMPL}\n")
            (hal / (media_lab.SERVICE + ".rc")).write_text("/vendor/bin/hw/" + media_lab.SERVICE)
            with patch.object(media_lab, "LOADER_SHA", hashlib.sha256(loader.encode()).hexdigest()):
                media_lab.stage(tree)
                self.assertTrue((header.parent / "mali_diag.h").is_file())
                self.assertEqual(header.read_text().count("if (error) dlMaliDiagnostics();"), 2)
                self.assertIn('DLMedia framebuffer', header.read_text())
                self.assertIn(media_lab.IMPL, product.read_text())
                self.assertNotIn("widevine", product.read_text().lower())
                with self.assertRaises(ValueError):
                    media_lab.stage(tree)
