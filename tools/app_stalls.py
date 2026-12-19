"""Extract fixed metrics from local Android 9 ANR reports without exporting raw logs."""

import argparse
import gzip
import json
import re
from pathlib import Path

APPS = {"com.netflix.ninja", "com.google.android.youtube.tv",
        "com.google.android.gms", "com.google.android.gms.persistent", "com.android.vending"}
LIMIT = 4 * 1024 * 1024


def cpu(text, name):
    target = r"TOTAL:" if name == "TOTAL" else r"\d+/" + re.escape(name) + ":"
    match = re.search(r"^\s*([0-9]+(?:\.[0-9]+)?)% " + target, text, re.M)
    return float(match[1]) if match else None


def report(text):
    # A trace may include system_server and other processes after the target.
    header = text.split("----- pid ", 1)[0]
    package = re.search(r"^Process: ([\w.]+)\s*$", header, re.M)
    if not package or package[1] not in APPS:
        return None
    name = package[1]
    reason = "other"
    for prefix, label in (("Input dispatching timed out", "input"),
                          ("executing service", "service"), ("Broadcast of Intent", "broadcast")):
        if re.search("^Subject: " + prefix, header, re.M):
            reason = label
    return {"app": name, "timeout": reason, "cpu_total_pct": cpu(header, "TOTAL"),
            "cpu_compositor_pct": cpu(header, "surfaceflinger"),
            "cpu_app_pct": cpu(header, name), "cpu_kswapd0_pct": cpu(header, "kswapd0")}


def traces(text):
    for part in text.split("----- pid "):
        cmd = re.search(r"^Cmd line: ([\w.]+)\s*$", part, re.M)
        if not cmd or cmd[1] not in APPS:
            continue
        threads = re.findall(r'^"(main|RenderThread)"([^\n]*(?:\n[ \t][^\n]*)*)', part, re.M)
        if not threads:
            continue
        main = "\n".join(stack for key, stack in threads if key == "main")
        render = "\n".join(stack for key, stack in threads if key == "RenderThread")
        yield {"app": cmd[1], "main_render_proxy": "RenderProxy::" in main,
               "render_swiftshader": "libGLESv2_swiftshader.so" in render,
               "render_compile": "sw::Nucleus::acquireRoutine" in render}


def inspect(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Informe mayor que 4 MiB")
    text = data.decode(errors="replace")
    return {"anr": report(text), "stacks": list(traces(text))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="+", type=Path)
    print(json.dumps([inspect(p) for p in parser.parse_args().reports], indent=2))
