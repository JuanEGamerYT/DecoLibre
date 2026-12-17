import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import audit_system as audit


class ImageTests(unittest.TestCase):
    def test_layout(self):
        props = {
            "ro.build.version.sdk": "28",
            "ro.product.cpu.abi": "armeabi-v7a",
            "ro.build.type": "user",
            "ro.build.characteristics": "tv",
        }
        self.assertEqual(audit.screen(props, True, False, True, 3221225472), [])
        props.update({"ro.build.type": "userdebug", "ro.treble.enabled": "true"})
        self.assertEqual(len(audit.screen(props, False, True, False, 3221225473)), 6)

    def test_recursive(self):
        graph = {
            "driver.so": {"liba.so"},
            "liba.so": {"libb.so"},
            "libb.so": {"liba.so", "absent.so"},
        }

        def symbols(path):
            return (
                {"a", "b", "c"},
                {"liba.so": {"a"}, "libb.so": {"b"}}.get(path.name, set()),
            )

        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(audit, "deps", lambda p: graph[p.name]),
            patch.object(audit, "symbols", symbols),
        ):
            for name in graph:
                (Path(root) / name).touch()
            report = audit.compare(Path(root), lambda *args, **kwargs: None)[
                "driver.so"
            ]
            self.assertEqual(report["missing"], ["absent.so"])
            self.assertEqual(report["unresolved_direct"], ["b", "c"])
            self.assertEqual(report["unresolved"], ["c"])

    def test_path_escape(self):
        with (
            patch.object(audit, "run", return_value="(NEEDED) [../lib.so]"),
            self.assertRaises(ValueError),
        ):
            audit.deps("bad")
