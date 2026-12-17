"""Capture just the non-personal properties used by the R329Q offline lab."""

import argparse
import io
import tarfile
import tempfile
from pathlib import Path

if __package__:
    from . import deco
    from . import r329q_lab as lab
else:
    import deco
    import r329q_lab as lab


def properties():
    nodes = {
        "/": ("compatible",),
        "/wireless-wlan": ("wifi_chip_type",),
        lab.HDMI: ("rockchip,phy_table",),
        lab.IR: ("compatible",),
        lab.CPU: ("operating-points",),
        lab.DDR: ("operating-points", "freq-table"),
        "/dram": ("dram_freq",),
        "/dram_timing": lab.TIMINGS,
    }
    for n in range(1, 10):
        nodes[f"{lab.IR}/ir_key{n}"] = ("rockchip,usercode", "rockchip,key_table")
    for node in (lab.SD, lab.SDIO, lab.EMMC):
        nodes[node] = ("clock-frequency", "clock-freq-min-max", "bus-width", "status")
    return {
        f"{node}/{field}".lstrip("/")
        for node, fields in nodes.items()
        for field in fields
    }


def unpack(data, out):
    expected = properties()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for item in archive:
            lab.checked(
                item.name in expected and item.isfile() and 0 < item.size <= 480,
                "archivo recibido",
            )
            expected.remove(item.name)
            path = out / item.name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(item).read())
    lab.checked(not expected, "propiedades faltantes")
    lab.render(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("equipo", type=deco.target)
    serial = cli.parse_args().equipo
    lab.checked(
        deco.shell(serial, "getprop ro.board.platform") == "rk322x", "plataforma"
    )
    lab.checked(deco.shell(serial, "uname -r") == "3.10.104", "kernel")
    lab.checked(
        deco.shell(serial, "cat /sys/block/mmcblk0/size") == "15269888", "capacidad"
    )
    cmd = "cd /sys/firmware/devicetree/base && tar cf - " + " ".join(
        sorted(properties())
    )
    data = deco.adb(serial, "shell", "-T", cmd)
    root = deco.ROOT / "local"
    root.mkdir(mode=0o700, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="tree-", dir=root))
    unpack(data, out)
    print(out)


if __name__ == "__main__":
    main()
