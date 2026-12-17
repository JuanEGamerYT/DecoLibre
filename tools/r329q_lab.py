"""Compile and compare an offline DTB candidate. Never accesses a block device."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

REVISION = "6c04d006ae881944d32c19e68b992d0bd5ab4fde"
ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "boards/r329q-v8.1"
IR = "/pwm@110b0030"
DDR = "/dvfs/vd_logic/pd_ddr/clk_ddr"
CPU = "/dvfs/vd_arm/pd_core/clk_core"
TIMINGS = (
    "phy_ddr3_clk_drv",
    "phy_dll_disb_freq",
    "dram_dll_disb_freq",
    "dram_odt_disb_freq",
    "ddr3_drv",
    "phy_odt_disb_freq",
    "phy_ddr3_cmd_drv",
)
SDIO = "/rksdmmc@30010000"
HDMI = "/hdmi@200a0000"
EMMC = "/rksdmmc@30020000"
SD = "/rksdmmc@30000000"


def checked(condition, name):
    if not condition:
        raise ValueError("Revisar manualmente " + name)


def cells(data):
    checked(0 < len(data) <= 480 and len(data) % 4 == 0, "longitud de propiedad")
    return struct.unpack(f">{len(data) // 4}I", data)


def read(live, node, field):
    return (live / node.lstrip("/") / field).read_bytes()


def ir_values(live):
    ref = json.loads((BOARD / "reference.json").read_text())["sha256"]
    result = {}
    for n in range(1, 10):
        node = f"{IR}/ir_key{n}"
        for prop in ("rockchip,usercode", "rockchip,key_table"):
            raw = read(live, node, prop)
            path = "/proc/device-tree" + node + "/" + prop
            checked(hashlib.sha256(raw).hexdigest() == ref[path], path)
            values = cells(raw)
            checked(
                len(values) == 1 if prop.endswith("usercode") else len(values) % 2 == 0,
                path,
            )
            result[node, prop] = values
    return result


def property_line(name, values):
    return name + " = <" + " ".join(hex(n) for n in values) + ">;"


def render(live):
    checked(read(live, "/", "compatible") == b"rockchip,rk3229\0", "compatible")
    checked(read(live, "/wireless-wlan", "wifi_chip_type") == b"ssv6x5x\0", "WiFi")
    keys = ir_values(live)
    source = [
        "/* Experimento local. No instalar. Adaptado al kernel Rockchip 3.10.104. */",
        '#include "rk3228a-box.dts"',
        "/ {",
        "    /delete-node/ key;",
        "    /delete-node/ gpio_poweroff;",
        '    wireless-wlan { wifi_chip_type = "ssv6x5x"; };',
        "    power-led { red { gpios = <&gpio0 8 0>; }; };",
        "};",
        "&pwm3 {",
        "    remote-gpios = <&gpio0 3 0>;",
        "    suspend1-gpios = <&gpio1 7 0>;",
        "    suspend2-gpios = <&gpio3 21 1>;",
        "    net1-gpios = <&gpio2 14 1>;",
    ]
    for n in range(1, 10):
        node = f"{IR}/ir_key{n}"
        source.append(f"    ir_key{n} {{")
        for field in ("rockchip,usercode", "rockchip,key_table"):
            source.append("        " + property_line(field, keys[node, field]))
        source.append("    };")
    source.append("};")
    for label, node, props in [
        ("sdio", SDIO, ("clock-frequency", "clock-freq-min-max")),
        ("dram", "/dram", ("dram_freq",)),
        ("dram_timing", "/dram_timing", TIMINGS),
        ("clk_ddr_dvfs_table", DDR, ("operating-points", "freq-table")),
        ("clk_core_dvfs_table", CPU, ("operating-points",)),
    ]:
        source.append("&" + label + " {")
        for field in props:
            source.append("    " + property_line(field, cells(read(live, node, field))))
        source.append("};")
    return "\n".join(source) + "\n"


def compile_dts(kernel, source, output):
    raw = subprocess.check_output(
        [
            "cpp",
            "-nostdinc",
            "-undef",
            "-D__DTS__",
            "-x",
            "assembler-with-cpp",
            "-I",
            kernel / "include",
            "-I",
            kernel / "arch/arm/boot/dts",
            source,
        ]
    )
    with output.with_suffix(".warnings").open("wb") as log:
        subprocess.run(
            ["dtc", "-I", "dts", "-O", "dtb", "-o", output, "-"],
            input=raw,
            stderr=log,
            check=True,
        )


def compare(live, blob):
    def get(node, field, kind="u"):
        return subprocess.check_output(
            ["fdtget", "-t", kind, blob, node, field], text=True
        ).strip()

    report = {}
    for node, props in [
        (HDMI, ("rockchip,phy_table",)),
        ("/dram", ("dram_freq",)),
        ("/dram_timing", TIMINGS),
        (CPU, ("operating-points",)),
        (DDR, ("operating-points", "freq-table")),
    ] + [
        (controller, ("clock-frequency", "clock-freq-min-max", "bus-width"))
        for controller in (SD, SDIO, EMMC)
    ]:
        for field in props:
            actual = tuple(map(int, get(node, field).split()))
            report[node + "/" + field] = actual == cells(read(live, node, field))
    for node, field in [
        ("/wireless-wlan", "wifi_chip_type"),
        (IR, "compatible"),
        (EMMC, "status"),
        (SD, "status"),
        (SDIO, "status"),
    ]:
        report[node + "/" + field] = (
            get(node, field, "s") == read(live, node, field).rstrip(b"\0").decode()
        )
    children = subprocess.check_output(
        ["fdtget", "-l", blob, IR], text=True
    ).splitlines()
    for (node, field), values in ir_values(live).items():
        report[node + "/" + field] = (
            node.split("/")[-1] in children
            and tuple(map(int, get(node, field).split())) == values
        )
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kernel", type=Path, help="Rockchip Linux " + REVISION)
    cli.add_argument(
        "live",
        type=Path,
        help="Copia privada del árbol activo de la unidad de referencia",
    )
    args = cli.parse_args()
    out = ROOT / "local/r329q-lab"
    out.mkdir(exist_ok=True, parents=True)
    dts = out / "r329q-lab.dts"
    dts.write_text(render(args.live))
    report = {}
    for file in [
        args.kernel / "arch/arm/boot/dts" / (n + ".dts")
        for n in ("rk3228a-box", "rk3228a-box-2layer")
    ] + [dts]:
        target = out / (file.stem + ".dtb")
        compile_dts(args.kernel, file, target)
        results = compare(args.live, target)
        report[file.stem] = results
        print(
            file.stem,
            sum(results.values()),
            "/",
            len(results),
            "propiedades de muestra. Arranque no probado.",
        )
    report["dtb_sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    checked(all(report[dts.stem].values()), "propiedades de la variante")


if __name__ == "__main__":
    main()
