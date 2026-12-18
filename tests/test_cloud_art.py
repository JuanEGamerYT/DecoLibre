import hashlib
import shutil
import subprocess
import unittest
from unittest.mock import patch

from tools import cloud_art


class ArtTests(unittest.TestCase):
    def test_version_required(self):
        with self.assertRaises(ValueError):
            cloud_art.patch(b"not Pie")

    def test_single_insertion(self):
        data = cloud_art.ANCHOR.encode()
        with patch.object(cloud_art, "SHA", hashlib.sha256(data).hexdigest()):
            self.assertEqual(cloud_art.patch(data), cloud_art.HOST + cloud_art.ANCHOR)

    @unittest.skipUnless(shutil.which("cpp"), "C preprocessor required")
    def test_host_only(self):
        for target, expected in (
            (["-D__x86_64__"], True),
            (["-D__arm__", "-D__ANDROID__"], False),
            (["-D__x86_64__", "-D__ANDROID__"], False),
        ):
            result = subprocess.run(
                ["cpp", "-P", "-undef", "-D__linux__", *target, "-"],
                text=True,
                input=cloud_art.HOST,
                capture_output=True,
                check=True,
            )
            self.assertEqual("kMapFixedNoReplace" in result.stdout, expected)
