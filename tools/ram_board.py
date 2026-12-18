"""Build a private SD-only RK322x test DTB from verified stock wiring."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

if __package__:
    from . import pie_board
    from . import r329q_lab as lab
else:
    import pie_board
    import r329q_lab as lab


def check_board(root):
    def get(node, prop):
        return lab.cells(lab.read(root, node, prop))

    def require(node, prop, *expected):
        lab.checked(get(node, prop) == expected, node + "/" + prop)

    for idx, offset, uv, lo, hi in [
        (1, "110b0010", 1100000, 950000, 1400000),
        (2, "110b0020", 1200000, 1000000, 1300000),
    ]:
        node = f"pwm-regulator{idx}"
        (phandle,) = get(f"pwm@{offset}", "phandle")
        require(node, "pwms", phandle, 0, 5000)
        for key, value in [
            ("id", idx),
            ("voltage", uv),
            ("min_voltage", lo),
            ("max_voltage", hi),
        ]:
            require(node, "rockchip,pwm_" + key, value)
    for bank, node, prop, pin in [
        (0, "wireless-wlan", "WIFI,host_wake_irq", 28),
        (2, "wireless-wlan", "WIFI,poweren_gpio", 26),
        (1, lab.SD, "cd-gpios", 17),
    ]:
        (phandle,) = get(f"pinctrl/gpio{bank}@111{bank + 1}0000", "phandle")
        require(node, prop, phandle, pin, 0)
    require("wireless-wlan", "sdio_vref", 1800)
    for node, hz in [(lab.SD, 37500000), (lab.SDIO, 50000000)]:
        require(node, "bus-width", 4)
        require(node, "clock-frequency", hz)
        lab.checked(lab.read(root, node, "status") == b"okay\0", node)
    lab.checked(
        lab.read(root, "wireless-wlan", "wifi_chip_type") == b"ssv6x5x\0", "chip"
    )
    lab.checked(
        (root / "modalias").read_text().strip() == "sdio:c07v3030d3030", "SDIO id"
    )


def build(kernel, live, board, out):
    check_board(board)
    source, keys = pie_board.render(live)
    source += """
&firmware_android { boot_devices = "30000000.dwmmc"; };
&emmc { status = "disabled"; };
&sdmmc {
    status = "okay";
    /delete-property/ cd-gpios;
    broken-cd;
    max-frequency = <37500000>;
};
&sdio {
    status = "okay";
    max-frequency = <50000000>;
};
"""
    dts = out / "rk3228a-r329q-sd.dts"
    dts.write_text(source)
    blob = dts.with_suffix(".dtb")
    lab.compile_dts(kernel, dts, blob)
    verify(blob, keys)
    return blob


def verify(blob, keys):
    def get(node, field, fmt="s"):
        return subprocess.check_output(
            ["fdtget", "-t", fmt, blob, node, field], text=True
        ).strip()

    for node in ("/dwmmc@30020000", "/wireless-bluetooth", "/wireless-wlan"):
        lab.checked(get(node, "status") == "disabled", node)
    for node in ("/dwmmc@30000000", "/dwmmc@30010000", "/hdmi-sound", lab.IR, lab.HDMI):
        lab.checked(get(node, "status") == "okay", node)
    for (node, field), values in keys.items():
        lab.checked(tuple(map(int, get(node, field, "u").split())) == values, node)
    lab.checked(get("/dwmmc@30000000", "max-frequency", "u") == "37500000", "SD")
    lab.checked(get("/dwmmc@30010000", "max-frequency", "u") == "50000000", "SDIO")
    lab.checked(
        get("/sdio-pwrseq", "reset-gpios", "u")
        == get("/pinctrl/gpio2@11130000", "phandle", "u") + " 26 1",
        "power",
    )
    lab.checked(
        get("/sdio-pwrseq", "phandle", "u")
        == get("/dwmmc@30010000", "mmc-pwrseq", "u"),
        "SDIO reset",
    )
    lab.checked(get("/hdmi-sound", "simple-audio-card,name") == "rockchip,hdmi", "HDMI")
    lab.checked(get("/firmware/android", "boot_devices") == "30000000.dwmmc", "SD boot")
    fstab = "/firmware/android/fstab"
    lab.checked(
        subprocess.check_output(["fdtget", "-l", blob, fstab], text=True).split()
        == ["system"],
        "fstab",
    )
    node = fstab + "/system"
    for field, value in [
        ("type", "ext4"),
        ("dev", "/dev/block/by-name/system"),
        ("fsmgr_flags", "wait,verify"),
    ]:
        lab.checked(get(node, field) == value, field)
    flags = get(node, "mnt_flags").split(",")
    lab.checked("ro" in flags and "rw" not in flags, "solo lectura")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("kernel", "ir", "board"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    out = Path(tempfile.mkdtemp(prefix="sd-board-", dir=lab.ROOT / "local"))
    print(build(args.kernel, args.ir, args.board, out))
    print(
        json.dumps(
            {
                "emmc_in_linux": False,
                "sdio_hz": 50000000,
                "wifi_tested": False,
                "boot_tested": False,
            }
        )
    )
