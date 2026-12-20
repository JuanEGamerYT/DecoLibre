import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from tools import aurora


class SettingsTest(unittest.TestCase):
    def test_host_only_board_keeps_developer_options(self):
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder)
            product = tree / "device/decolibre/pie"
            (product / "sepolicy").mkdir(parents=True)
            (product / "decolibre9_arm.mk").write_text("android.hardware.drm@1.0-service")
            fixtures = {
                aurora.AUDIO: aurora.HDMI_LOOKUP,
                aurora.PLAYBACK: "startQueuedActions();",
                aurora.TV / "AndroidManifest.xml": "</application>",
                aurora.JAVA / "MainFragment.java": "setPreferencesFromResource(R.xml.main_prefs, null);",
                aurora.DEVELOPMENT: aurora.USB_LOOKUP + "\nlong functions = manager.getCurrentFunctions();",
            }
            for rel, text in fixtures.items():
                (tree / rel).parent.mkdir(parents=True, exist_ok=True)
                (tree / rel).write_text(text)
            with patch.dict(aurora.HASHES, {k: aurora.sha256(v.encode()).hexdigest()
                                             for k, v in fixtures.items()}):
                aurora.stage(tree)
            result = (tree / aurora.DEVELOPMENT).read_text()
            self.assertIn("if (manager == null)", result)
            self.assertIn("mUsbConfiguration.setVisible(false);", result)
            self.assertLess(result.index("return;"), result.index("manager.getCurrentFunctions()"))
