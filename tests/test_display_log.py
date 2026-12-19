import unittest

from tools.display_log import analyze


def line(version):
    return f"[ 0.5] dwhdmi-rockchip 200a0000.hdmi: Detected HDMI TX controller v{version} with HDCP"


class DisplayTest(unittest.TestCase):
    def test_controller(self):
        for v in ("2.01a", "2.119"):
            info = analyze([line(v), line(v)])
            self.assertEqual(info["hdmi_tx"], [v])
            self.assertEqual(info["rk44_hdr_infoframe"], "blocked")
        for v in ("2.11A", "3.000"):
            self.assertEqual(analyze([line(v)])["rk44_hdr_infoframe"], "revision_only")

    def test_ambiguous(self):
        for sample in ([], [line("2.01a"), line("2.11a")], [line("2.11aa")],
                       [line("2.01a").replace("200a0000", "other")]):
            self.assertEqual(analyze(sample)["rk44_hdr_infoframe"], "unknown")

    def test_gpu(self):
        info = analyze(["DLMedia mali kernel API=900 matches reference 900=1",
                        "DLMedia ion open errno=0", "DLMedia fb open errno=13 private",
                        "Mali device driver loaded"])
        self.assertEqual(info["mali"], [{"api": 900, "driver_accepts_900": True}])
        self.assertEqual(info["errors"], [{"operation": "fb open", "errno": 13}])
        self.assertNotIn("private", str(info))
        self.assertFalse(analyze(["Mali device driver loaded"])["mali"])
