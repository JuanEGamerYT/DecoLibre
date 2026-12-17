import unittest
from tools.check_emmc import check_fstab

SAMPLE = "\n".join(
    f"/dev/block/platform/30020000.rksdmmc/by-name/{part} /{target} ext4 ro wait"
    for part, target in (("system", "system"), ("userdata", "data"),
                         ("cache", "cache"), ("misc", "misc"), ("metadata", "metadata"))
)


class Storage(unittest.TestCase):
    def test_consistent(self):
        check_fstab(SAMPLE)

    def test_wrong_controller_or_mount(self):
        for invalid in (SAMPLE.replace("30020000", "30000000", 1),
                        SAMPLE.replace("30020000", "ff520000"),
                        SAMPLE.replace("ro wait", "rw wait"),
                        SAMPLE.splitlines()[0], SAMPLE + "\n" + SAMPLE):
            with self.assertRaises(ValueError):
                check_fstab(invalid)
