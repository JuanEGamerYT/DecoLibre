import unittest
from tools.tv_performance import sample, summary


class PerformanceTest(unittest.TestCase):
    def test_interval(self):
        a = sample("cpu 10 0 10 50 7 0 0 0 42\npswpin 7")
        b = sample("cpu 45 0 25 90 17 0 0 0 100\npswpin 11\nSwapTotal: 262140 kB\n"
                   "SwapFree: 260000 kB\n/dev/block/private 100 20 80 20% /data")
        out = summary(a, b, "GLES: ARM, Mali-400 MP, private",
                      "Total frames rendered: 120\nJanky frames: 9",
                      "Total frames rendered: 60\nJanky frames: 2")
        self.assertEqual((out["cpu_busy_pct"], out["cpu_iowait_pct"]), (50, 10))
        self.assertEqual((out["frames"], out["janky_frames"]), (60, 7))
        self.assertEqual((out["swap_used_kib"], out["pswpin"]), (2140, 4))
        self.assertEqual(out["renderer"], "Mali-400")
        self.assertEqual(out["data_free_kib"], 80)
        self.assertNotIn("private", str(out))

    def test_missing_and_reset(self):
        out = summary({"pswpin": 100}, {"pswpin": 1}, "Google SwiftShader",
                      "Janky frames: 1", "Janky frames: 4")
        self.assertEqual(out["renderer"], "SwiftShader")
        for key in ("cpu_busy_pct", "pswpin", "frames", "janky_frames", "data_free_kib"):
            self.assertIsNone(out[key])
