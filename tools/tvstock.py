"""Identify the separate TVStock archive. Never execute or extract its installer."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

NAME = "open_gapps-arm-9.0-tvstock-20220215.zip"
SHA256 = "02c09b0e2badc53c8144cb3df7489779ef79b29f49ea0b08120acf50e67b6d1f"


def inspect(path):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("No corresponde al archivo de referencia TVStock ARM 9.0")
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError("Archivo incompleto")
        props = dict(
            line.split("=", 1)
            for line in z.read("g.prop").decode().splitlines()
            if "=" in line
        )
        required = {
            "arch": "arm",
            "sdk": "28",
            "platform": "9.0",
            "open_type": "tvstock",
            "open_version": "20220215",
        }
        for k, v in required.items():
            if props.get("ro.addon." + k) != v:
                raise ValueError(k)
        packs = sorted(
            n.split("/")[1].split("-")[0]
            for n in z.namelist()
            if n.startswith(("Core/", "GApps/")) and n.endswith(".tar.lz")
        )
        return {
            "archive": NAME,
            "sha256": SHA256,
            "packages": packs,
            "launchers": [n for n in packs if n.endswith("launcher")],
            "installed": False,
            "compatible_with_lab_installer": False,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(inspect(parser.parse_args().archive), indent=2))
