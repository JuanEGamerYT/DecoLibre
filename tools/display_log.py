"""Read one local RK322x boot log. Only emit fixed fields, never raw lines."""

import argparse
import json
import re
from pathlib import Path

# Linux 4.4, drivers/gpu/drm/bridge/synopsys/dw-hdmi.c
# hdmi_config_hdr_infoframe() checks the hardware revision before any EDID data.
MIN_INFOFRAME = 0x211A
TX = re.compile(r"\b200a0000\.hdmi: Detected HDMI TX controller v"
                r"([0-9a-fA-F])\.([0-9a-fA-F]{3})(?=\s|$)")
API = re.compile(r"\bDLMedia mali kernel API=(\d{1,5}) matches reference 900=([01])\b")
ERROR = re.compile(r"\bDLMedia (mali open|mali version|ion open|fb open|fb query) errno=(\d{1,4})\b")


def analyze(lines):
    versions, apis, errors = set(), set(), set()
    for line in lines:
        if match := TX.search(line):
            versions.add(int("".join(match.groups()), 16))
        if match := API.search(line):
            apis.add((int(match[1]), bool(int(match[2]))))
        if (match := ERROR.search(line)) and int(match[2]):
            errors.add((match[1], int(match[2])))
    gate = "unknown"
    if len(versions) == 1:
        gate = "blocked" if min(versions) < MIN_INFOFRAME else "revision_only"
    return {
        "hdmi_tx": [f"{v >> 12:x}.{v & 4095:03x}" for v in sorted(versions)],
        "rk44_hdr_infoframe": gate,
        "mali": [{"api": api, "driver_accepts_900": ok} for api, ok in sorted(apis)],
        "errors": [{"operation": op, "errno": code} for op, code in sorted(errors)],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    with parser.parse_args().log.open(errors="replace") as log:
        print(json.dumps(analyze(log), indent=2))
