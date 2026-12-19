import gzip
import tempfile
import unittest
from pathlib import Path

from tools.app_stalls import inspect, report, traces


class StallsTest(unittest.TestCase):
    def test_redaction(self):
        sample = """Process: com.netflix.ninja
Subject: executing service private
  261% 190/surfaceflinger: private
  77% 1484/com.netflix.ninja: private
  2.3% 51/kswapd0: private
99% TOTAL: private
"""
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "sample.gz"
            file.write_bytes(gzip.compress(sample.encode()))
            result = inspect(file)
        self.assertEqual(result["anr"], {"app": "com.netflix.ninja", "timeout": "service",
                         "cpu_total_pct": 99, "cpu_compositor_pct": 261,
                         "cpu_app_pct": 77, "cpu_kswapd0_pct": 2.3})
        self.assertNotIn("private", str(result))
        self.assertIsNone(report("Process: private"))
        self.assertIsNone(report("Process: com.netflix.ninja")["cpu_app_pct"])

    def test_thread_boundaries(self):
        sample = '''----- pid 12 -----
Cmd line: com.netflix.ninja
"main" Native
  native: RenderProxy::setStopped
"RenderThread" Native
  native: libGLESv2_swiftshader.so
"RenderThread" Native
  native: idle
"other"
  sw::Nucleus::acquireRoutine
----- pid 13 -----
Cmd line: system_server
"RenderThread" Native
  sw::Nucleus::acquireRoutine
'''
        self.assertEqual(list(traces(sample)), [{"app": "com.netflix.ninja",
                         "main_render_proxy": True, "render_swiftshader": True,
                         "render_compile": False}])
