"""Read aggregate metrics from an authorized Pie TV. No changes, IDs or raw logs."""
import argparse
import json
import re
import subprocess
import time

if __package__:
    from . import deco
else:
    import deco

APPS = {"inicio": "org.decolibre.home", "youtube": "com.google.android.youtube.tv",
        "netflix": "com.netflix.ninja"}
SAMPLE = """grep '^cpu ' /proc/stat
grep -E '^(MemAvailable|SwapTotal|SwapFree):' /proc/meminfo
grep -E '^(pswpin|pswpout|pgmajfault) ' /proc/vmstat
df -k /data | tail -n 1
echo end"""


def sample(text):
    result = {}
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "cpu" and len(fields) >= 9 and all(x.isdigit() for x in fields[1:9]):
            result["ticks"] = list(map(int, fields[1:9]))
        if len(fields) >= 2 and fields[1].isdigit():
            if fields[0] in ("MemAvailable:", "SwapTotal:", "SwapFree:"):
                result[fields[0][:-1]] = int(fields[1])
            if fields[0] in ("pswpin", "pswpout", "pgmajfault"):
                result[fields[0]] = int(fields[1])
        if len(fields) == 6 and fields[-1] == "/data" and fields[3].isdigit():
            result["free"] = int(fields[3])
    return result


def diff(a, b, key):
    if key in a and key in b and b[key] >= a[key]:
        return b[key] - a[key]
    return None


def summary(a, b, egl, gfx, previous):
    out = {"cpu_busy_pct": None, "cpu_iowait_pct": None,
           "ram_available_kib": b.get("MemAvailable"), "data_free_kib": b.get("free"),
           "swap_total_kib": b.get("SwapTotal"), "swap_used_kib": None,
           "frames": None, "janky_frames": None, "renderer": "unknown"}
    if "ticks" in a and "ticks" in b:
        d = [y-x for x, y in zip(a["ticks"], b["ticks"])]
        if min(d) >= 0 and sum(d):
            out["cpu_busy_pct"] = round(100 * (sum(d)-d[3]-d[4])/sum(d), 1)
            out["cpu_iowait_pct"] = round(100 * d[4]/sum(d), 1)
    if "SwapTotal" in b and "SwapFree" in b and b["SwapFree"] <= b["SwapTotal"]:
        out["swap_used_kib"] = b["SwapTotal"] - b["SwapFree"]
    for name in ("pswpin", "pswpout", "pgmajfault"):
        out[name] = diff(a, b, name)
    for key, label in (("frames", "Total frames rendered"), ("janky_frames", "Janky frames")):
        pattern = rf"(?m)^\s*{label}:\s*(\d+)"
        x, y = re.findall(pattern, previous), re.findall(pattern, gfx)
        if len(x) == len(y) == 1 and int(y[0]) >= int(x[0]):
            out[key] = int(y[0]) - int(x[0])
    if "swiftshader" in egl.lower():
        out["renderer"] = "SwiftShader"
    elif re.search(r"(?i)\bMali[- ]?400\b", egl):
        out["renderer"] = "Mali-400"
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ip", type=deco.target)
    parser.add_argument("app", choices=APPS)
    parser.add_argument("--seconds", type=int, default=30, choices=range(5, 121), metavar="5-120")
    args = parser.parse_args()
    if deco.adb(args.ip, "get-state").strip() != b"device":
        raise SystemExit("ADB sin autorización")
    cmd = "dumpsys gfxinfo " + APPS[args.app] + " | grep -E 'Total frames rendered:|Janky frames:'; echo end"
    egl = deco.shell(args.ip, "dumpsys SurfaceFlinger | grep 'GLES:'; echo end")
    before = deco.shell(args.ip, cmd)
    a = sample(deco.shell(args.ip, SAMPLE))
    time.sleep(args.seconds)
    b = sample(deco.shell(args.ip, SAMPLE))
    print(json.dumps(summary(a, b, egl, deco.shell(args.ip, cmd), before), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise SystemExit("No se pudo completar la lectura por ADB")
