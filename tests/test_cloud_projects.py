import hashlib
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

from tools import cloud_projects


class CloudProjectsTests(unittest.TestCase):
    def test_wrong_manifest(self):
        with self.assertRaises(ValueError):
            cloud_projects.reduced(b"<manifest/>")

    def test_keep_arm_linux_and_tv(self):
        root = ET.Element("manifest")
        for path in (
            "device/google/atv",
            "prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-4.9",
            "prebuilts/python/linux-x86/2.7.5",
            "prebuilts/sdk",
            "prebuilts/android-emulator",
            "device/google/wahoo",
        ):
            ET.SubElement(root, "project", name="platform/" + path, path=path)
        data = ET.tostring(root)
        with patch.object(cloud_projects, "SHA", hashlib.sha256(data).hexdigest()):
            result = ET.fromstring(cloud_projects.reduced(data))
        self.assertEqual(
            [(node.tag, node.attrib["name"]) for node in result],
            [
                ("remove-project", "platform/prebuilts/android-emulator"),
                ("remove-project", "platform/device/google/wahoo"),
            ],
        )
