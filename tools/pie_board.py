"""Private DTB experiment for the R329Q_V8.1 IR receiver with Rockchip 4.4."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

if __package__:
    from . import r329q_lab as lab
else:
    import r329q_lab as lab


def render(live):
    lab.checked(lab.read(live, "/", "compatible") == b"rockchip,rk3229\0", "compatible")
    lab.checked(
        lab.read(live, "/wireless-wlan", "wifi_chip_type") == b"ssv6x5x\0", "radio"
    )
    keys = lab.ir_values(live)
    lines = [
        "/* Offline test only. Do not flash. */",
        '#include "rk3229-evb-android.dts"',
        "/ {",
        ' model = "DecoLibre 9 R329Q V8.1 IR laboratory";',
        ' wireless-wlan { status = "disabled"; /delete-property/ wifi_chip_type; };',
        ' wireless-bluetooth { status = "disabled"; };',
        "};",
        '&sdio { status = "disabled"; };',
        # /vendor is covered by the verified system partition on this layout.
        "&firmware_android { fstab { /delete-node/ vendor; }; };",
        "&pwm3 {",
    ]
    for i in range(1, 10):
        node = f"{lab.IR}/ir_key{i}"
        # MAX_NUM_KEYS in rockchip_pwm_remotectl.h, two cells per key.
        lab.checked(len(keys[node, "rockchip,key_table"]) <= 120, "MAX_NUM_KEYS")
        lines.append(f" ir_key{i} {{")
        for field in ("rockchip,usercode", "rockchip,key_table"):
            lines.append("  " + lab.property_line(field, keys[node, field]))
        lines.append(" };")
    return "\n".join(lines + ["};", ""]), keys


def build(kernel, live, out):
    dts, keys = render(live)
    source = out / "decolibre9-ir.dts"
    source.write_text(dts)
    dtb = source.with_suffix(".dtb")
    lab.compile_dts(kernel, source, dtb)

    def get(node, field, kind="s"):
        return subprocess.check_output(
            ["fdtget", "-t", kind, dtb, node, field], text=True
        ).strip()

    children = subprocess.check_output(
        ["fdtget", "-l", dtb, lab.IR], text=True
    ).splitlines()
    lab.checked(set(children) == {f"ir_key{i}" for i in range(1, 10)}, "perfiles")
    for (node, field), values in keys.items():
        lab.checked(tuple(map(int, get(node, field, "u").split())) == values, node)
    for node in (lab.IR, lab.HDMI, "/dwmmc@30020000", "/dwmmc@30000000"):
        lab.checked(get(node, "status") == "okay", node)
    for node in ("/wireless-wlan", "/wireless-bluetooth", "/dwmmc@30010000"):
        lab.checked(get(node, "status") == "disabled", node)
    fstab = "/firmware/android/fstab"
    mounts = subprocess.check_output(
        ["fdtget", "-l", dtb, fstab], text=True
    ).splitlines()
    lab.checked(mounts == ["system"], "montajes tempranos")
    lab.checked(get(fstab + "/system", "dev") == "/dev/block/by-name/system", "system")
    lab.checked(get(fstab + "/system", "type") == "ext4", "tipo")
    lab.checked("ro" in get(fstab + "/system", "mnt_flags").split(","), "solo lectura")
    lab.checked(
        "verify" in get(fstab + "/system", "fsmgr_flags").split(","), "verificación"
    )
    parts = json.loads((lab.BOARD / "reference.json").read_text())["partitions"]
    report = {
        "ir_profiles": len(children),
        "ir_fields_verified": len(keys),
        "keys": sum(
            len(v) // 2 for (_, f), v in keys.items() if f == "rockchip,key_table"
        ),
        "vendor_path": "/system/vendor",
        "early_mounts": mounts,
        "vendor_hal_verified": False,
        "vendor_in_stock_map": any(p.endswith("/vendor") for p in parts),
        "radio_enabled": False,
        "boot_verified": False,
        "installable": False,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kernel", type=Path)
    cli.add_argument("live", type=Path)
    args = cli.parse_args()
    out = Path(tempfile.mkdtemp(dir=lab.ROOT / "local", prefix="pie-ir-"))
    print(out)
    print(build(args.kernel, args.live, out))
