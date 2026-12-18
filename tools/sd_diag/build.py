"""Build a diagnostic SD file. No block devices or mounted filesystems."""

import argparse
import gzip
import hashlib
import os
import shlex
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    "mt.pre": "c0c7ec00e82f3434e6a80b35f4659e6ac6633c9f2c0679f6c93c5c6589bf0504",
    "mt.kernel": "d93588d737ed3a891725ad89cfb563346bbc961cd8a776a9f371bc7026d6831d",
    "mt.dtb": "1726b4706d2ab4a401588578fd976bbcda19e2baef824f9dae1e06f6f316f9b5",
    "zImage": "04f4c84a9ac050b4edd5603e1ed7a6aa8a136cad57e57e3e6253c712e78af054",
    "board.dtb": "f89a6a7d0241109ce7a4e25e4a33f490f4e7a45dd1bad08934a5677542fd4e0b",
    "busybox": "0a58280553462be5d8064f510a8abceef2610fb549d82f52027bcfc9cbdf9d1d",
}
APPS = "sh mount umount cat grep tr cut ifconfig sleep uname dmesg tail sync [ test"
MIB = 1 << 20


def run(*args, **kw):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, **kw).stdout


def prefix(raw):
    if len(raw) != 16 * MIB or raw[510:512] != b"\x55\xaa":
        raise ValueError("MBR inválido")
    data = bytearray(raw)
    data[440:446] = b"DL9D\0\0"
    data[446:510] = struct.pack(
        "<B3sB3sII", 128, b"\xfe\xff\xff", 14, b"\xfe\xff\xff", 32768, 131072
    ) + bytes(48)
    return data


def archive(folder, busybox):
    root = folder / "root"
    for name in ("bin", "sys", "proc", "dev", "tmp", "card"):
        (root / name).mkdir(parents=True)
    shutil.copyfile(HERE / "init", root / "init")
    (root / "init").chmod(0o755)
    shutil.copyfile(busybox, root / "bin/busybox")
    (root / "bin/busybox").chmod(0o755)
    for command in APPS.split():
        (root / "bin" / command).symlink_to("busybox")
    run(
        *shlex.split(os.environ.get("CC", "arm-linux-gnueabihf-gcc")),
        "-Os",
        "-static",
        "-s",
        "-Wall",
        "-Werror",
        HERE / "bars.c",
        "-o",
        root / "bin/bars",
    )
    names = "".join(str(p.relative_to(root)) + "\n" for p in sorted(root.rglob("*")))
    data = run(
        "cpio",
        "--quiet",
        "-o",
        "-H",
        "newc",
        "--owner=0:0",
        "--reproducible",
        cwd=root,
        input=names.encode(),
    )
    initrd = folder / "ramdisk.gz"
    initrd.write_bytes(gzip.compress(data, mtime=0))
    return initrd


def wrap(kind, src, dst):
    run(
        "mkimage",
        "-A",
        "arm",
        "-O",
        "linux",
        "-T",
        kind,
        "-C",
        "none",
        "-a",
        "0",
        "-e",
        "0",
        "-n",
        "DecoLibre diag",
        "-d",
        src,
        dst,
    )
    raw = dst.read_bytes()
    magic, hcrc, _, size, _, _, dcrc = struct.unpack_from(">7I", raw)
    if (
        magic != 0x27051956
        or len(raw) != 64 + size
        or zlib.crc32(raw[64:]) != dcrc
        or zlib.crc32(raw[:4] + bytes(4) + raw[8:64]) != hcrc
    ):
        raise ValueError("Imagen U-Boot inválida")


def build(src, dest):
    if dest.exists() or dest.is_symlink():
        raise ValueError("Usá una ruta de salida nueva")
    for name, expected in PINS.items():
        p = src / name
        if (
            p.is_symlink()
            or not p.is_file()
            or hashlib.sha256(p.read_bytes()).hexdigest() != expected
        ):
            raise ValueError("Entrada no verificada: " + name)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        w = Path(tmp)
        files = {"DL.KRN": src / "zImage", "MT.KRN": src / "mt.kernel"}
        for name, base in [("DL.DTB", "board.dtb"), ("MT.DTB", "mt.dtb")]:
            blob = w / name
            shutil.copyfile(src / base, blob)
            node = "/dwmmc@30020000"
            run("fdtput", "-t", "s", blob, node, "status", "disabled")
            for path, expected in [
                (node, b"disabled"),
                ("/dwmmc@30000000", b"okay"),
                ("/hdmi@200a0000", b"okay"),
            ]:
                if run("fdtget", blob, path, "status").strip() != expected:
                    raise ValueError(path)
            files[name] = blob
        wrap("ramdisk", archive(w, src / "busybox"), w / "UINITRD")
        wrap("script", HERE / "boot.cmd", w / "BOOT.SCR")
        (w / "DECO.ID").write_bytes(b"DL9-DIAG-R329Q-V1\n")
        (w / "LEEME.TXT").write_bytes(
            (HERE / "LEEME.txt").read_text().replace("\n", "\r\n").encode()
        )
        for name in ["UINITRD", "BOOT.SCR", "DECO.ID", "LEEME.TXT"]:
            files[name] = w / name
        fat = w / "boot.fat"
        run("mkfs.fat", "-C", "-F", "16", "-n", "DL9DIAG", "-h", "32768", fat, "65536")
        for name, path in files.items():
            run("mcopy", "-i", fat, path, "::" + name)
        run("fsck.fat", "-n", fat)
        disk = w / "disk.img"
        with disk.open("xb") as out:
            out.write(prefix((src / "mt.pre").read_bytes()))
            with fat.open("rb") as f:
                shutil.copyfileobj(f, out)
        run("sfdisk", "--verify", disk)
        for name, path in files.items():
            if (
                run("mtype", "-i", str(disk) + "@@16777216", "::" + name)
                != path.read_bytes()
            ):
                raise ValueError(name)
        os.link(disk, dest)
        print(hashlib.sha256(dest.read_bytes()).hexdigest(), dest.name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("inputs", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.inputs.resolve(), args.output.absolute())
