import unittest

from tools.boot_log import issues

LOG = """init: init first stage started!
init: [libfs_mgr]Enabling dm-verity for system (mode 0)
init: [libfs_mgr]__mount(source=/dev/block/dm-0,target=/system,type=ext4)=0: Success
init: init second stage started!
EXT4-fs (vda3): mounted filesystem with ordered data mode.
init: starting service 'vendor.keymaster-4-0'...
init: starting service 'vendor.hwcomposer-2-1'...
init: starting service 'surfaceflinger'...
init: starting service 'zygote'...
init: starting service 'keystore'...
init: processing action (sys.boot_completed=1) from (/init.rc:1)
"""


class BootLogTest(unittest.TestCase):
    def test_order(self):
        self.assertEqual(issues(LOG), [])
        self.assertTrue(issues(LOG.replace("dm-0", "vda2")))
        self.assertTrue(
            issues(LOG.replace("sys.boot_completed=1", "sys.boot_completed=0"))
        )
        self.assertTrue(issues("\n".join(reversed(LOG.splitlines()))))

    def test_restart(self):
        for line in (
            "Kernel panic",
            "Service 'keystore' (pid 12) received signal 6",
            "permissive=1",
        ):
            self.assertTrue(issues(LOG + line))
