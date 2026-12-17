"""Write a Repo local manifest for a Linux ARM Pie system-only build."""

import hashlib
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SHA = "df46f29d1c6d48d60ff6c7e029bf7e91161cdde2ab7d7707bd3ead669cabe3ef"
SKIP = (
    "device/linaro/",
    "device/google/cuttlefish",
    "device/google/marlin",
    "device/google/muskie",
    "device/google/taimen",
    "device/google/wahoo",
    "prebuilts/android-emulator",
    "prebuilts/qemu-kernel",
    "prebuilts/gdb/linux-x86",
    "prebuilts/gcc/linux-x86/mips/",
    "prebuilts/gcc/linux-x86/host/x86_64-w64-mingw32",
)


def reduced(data):
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("El manifiesto no coincide con Pie r61")
    root = ET.Element("manifest")
    for project in ET.fromstring(data).findall("project"):
        if project.attrib["path"].startswith(SKIP):
            ET.SubElement(root, "remove-project", name=project.attrib["name"])
    return ET.tostring(root, encoding="unicode")


if __name__ == "__main__":
    print(reduced(Path(sys.argv[1]).read_bytes()))
