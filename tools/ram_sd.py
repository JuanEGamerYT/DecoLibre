"""Create a local, SD-only lab disk file. No device path or flashing commands."""

import argparse
import gzip
import hashlib
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

if __package__:
    from . import audit_system, lab_payload, ram_board, ram_lab, tv_apps
    from . import r329q_lab as lab
else:
    import audit_system
    import lab_payload
    import r329q_lab as lab
    import ram_board
    import ram_lab
    import tv_apps

BOOT_SHA = "8befc53d1a170bb03d5a701fe7157b0346c495bb81f7baa9ffdc45cb77686f83"
KEY_SHA = "5b5790b5632958cc53ad4358eec77a40f9d4ee09e338280726113d3e13759d3d"
MIB = 1 << 20
SYSTEM = 3072 * MIB
BOOT_START, SYSTEM_START = 16 * MIB, 112 * MIB
DATA_START = SYSTEM_START + SYSTEM
DATA_MIB = 768
DISK_SIZE = DATA_START + (DATA_MIB + 1) * MIB
CONFIG = """default decolibre
timeout 10
label decolibre
  linux /zImage
  initrd /ramdisk.img
  fdt /board.dtb
  append console=ttyFIQ0 androidboot.hardware=rk30board androidboot.console=ttyFIQ0 androidboot.bootdevice=30000000.dwmmc rootwait
"""


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ramdisk(path, extras=None, apps=False):
    lab.checked(0 < path.stat().st_size <= 12 * MIB, "ramdisk size")
    with gzip.open(path) as f:
        raw = f.read(64 * MIB + 1)
    lab.checked(len(raw) <= 64 * MIB, "ramdisk limit")
    pos = 0
    files = {}
    while True:
        header = raw[pos : pos + 110]
        lab.checked(len(header) == 110 and header[:6] == b"070701", "newc")
        size = int(header[54:62], 16)
        length = int(header[94:102], 16)
        pos += 110
        lab.checked(
            0 < length <= 4096 and raw[pos + length - 1 : pos + length] == b"\0", "name"
        )
        name = raw[pos : pos + length - 1].decode().removeprefix("./")
        pos = (pos + length + 3) & ~3
        if name == "TRAILER!!!":
            break
        lab.checked(name not in files and pos + size <= len(raw), "archive contents")
        files[name] = raw[pos : pos + size]
        pos = (pos + size + 3) & ~3
    lab.checked(files.get("init", b"").startswith(b"\x7fELF"), "init")
    lab.checked(files.get("vendor") == b"/system/vendor", "vendor link")
    lab.checked(
        files.get("init.rk30board.rc")
        == (ram_lab.LAB / "init.rk30board.rc").read_bytes()
        + (lab_payload.APPS_RC if apps else b""),
        "SD data mount",
    )
    for name, expected in (extras or {}).items():
        lab.checked(files.get(name) == (expected or b""), name)
    key = files["verity_key"]
    lab.checked(hashlib.sha256(key).hexdigest() == KEY_SHA, "AOSP development key")
    return key


def metadata_block(blocks):
    # Pie appends the SHA-256 tree before its signed metadata (then FEC).
    lab.checked(blocks > 1, "invalid data size")
    offset = blocks
    while blocks > 1:
        blocks = (blocks + 127) // 128
        offset += blocks
    return offset


def verity(image, key):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding, rsa

    with image.open("rb") as f:
        f.seek(1024)
        sb = f.read(1024)
        blocks = struct.unpack_from("<I", sb, 4)[0]
        lab.checked(
            sb[56:58] == b"\x53\xef" and struct.unpack_from("<I", sb, 24)[0] == 2,
            "ext4",
        )
        lab.checked(0 < blocks * 4096 < SYSTEM, "verity space")
        f.seek(metadata_block(blocks) * 4096)
        magic, version, signature, size = struct.unpack("<II256sI", f.read(268))
        lab.checked(
            magic == 0xB001B001 and version == 0 and 0 < size < 4096, "verity header"
        )
        table = f.read(size)
    pub = rsa.RSAPublicNumbers(
        int.from_bytes(key[-4:], "little"), int.from_bytes(key[8:264], "little")
    ).public_key()
    pub.verify(signature, table, padding.PKCS1v15(), hashes.SHA256())
    fields = table.decode().split()
    lab.checked(
        len(fields) == 10
        and fields[:8]
        == [
            "1",
            "/dev/block/by-name/system",
            "/dev/block/by-name/system",
            "4096",
            "4096",
            str(blocks),
            str(blocks),
            "sha256",
        ],
        "verity table",
    )
    root, salt = fields[8:]
    lab.checked(
        all(re.fullmatch("[0-9a-fA-F]{64}", v) for v in (root, salt)),
        "verity root and salt",
    )
    subprocess.run(
        [
            "veritysetup",
            "verify",
            "--no-superblock",
            "--format=1",
            "--data-block-size=4096",
            "--hash-block-size=4096",
            f"--data-blocks={blocks}",
            f"--hash-offset={blocks * 4096}",
            "--salt=" + salt,
            str(image),
            str(image),
            root,
        ],
        check=True,
    )
    return root


def verify_system(image, initrd):
    lab.checked(image.stat().st_size == SYSTEM, "partition size")
    key = ramdisk(initrd)
    flags = audit_system.audit(image)["reject"]
    lab.checked(not flags, str(flags))
    for name in (
        "hw/audio.primary.rk30board",
        "hw/gralloc.default",
        "egl/libEGL_swiftshader",
        "egl/libGLESv2_swiftshader",
    ):
        report = audit_system.run(
            "debugfs", "-R", "stat /vendor/lib/" + name + ".so", image
        )
        lab.checked("Type: regular" in report, name)
    return verity(image, key)


def copy_at(disk, path, start):
    disk.seek(start)
    with path.open("rb") as f:
        shutil.copyfileobj(f, disk, 4 * MIB)
    disk.flush()
    disk.seek(start)
    expected = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(4 * MIB):
            lab.checked(disk.read(len(chunk)) == chunk, "disk readback")
            expected.update(chunk)
    return expected.hexdigest()


def build(uboot, kernel, initrd, blob, live, system, radio=None, apps=None):
    for path in (uboot, kernel, initrd, blob, system):
        lab.checked(path.is_file() and not path.is_symlink(), path.name)
    lab.checked(sha(uboot) == BOOT_SHA, "RK322x U-Boot")
    lab.checked(
        0 < kernel.stat().st_size < 12 * MIB
        and kernel.read_bytes()[36:40] == bytes.fromhex("18286f01"),
        "zImage",
    )
    ram_board.verify(blob, lab.ir_values(live))
    print("Verity", verify_system(system, initrd))
    out = Path(tempfile.mkdtemp(prefix="ram-sd-", dir=lab.ROOT / "local"))
    print(out, flush=True)
    config = CONFIG.replace(" rootwait", " video=HDMI-A-1:1280x720@60 rootwait")
    additions = lab_payload.radio_files(radio, kernel) if radio else {}
    partitions = []
    copies = []
    extra_size = 0
    if radio:
        config = config.replace(
            " rootwait", " androidboot.decolibre_wifi=ssv6256p rootwait"
        )
    if apps:
        oem = tv_apps.build(apps, tv_apps.PINS)
        shutil.copyfile(oem.parent / "apps.json", out / "apps.json")
        extra_size = oem.stat().st_size
        offset = DISK_SIZE - MIB
        partitions = [
            "-n",
            f"4:{offset // 512}:+{extra_size // MIB}M",
            "-c",
            "4:dl9apps",
        ]
        copies = [(oem, offset)]
    if radio or apps:
        private = out / "private.img"
        lab_payload.write(
            initrd,
            (ram_lab.LAB / "init.rk30board.rc").read_bytes(),
            additions,
            bool(apps),
            private,
        )
        lab.checked(
            ramdisk(private, additions, bool(apps)) == ramdisk(initrd),
            "clave de desarrollo",
        )
        initrd = private
    boot = out / "boot"
    (boot / "extlinux").mkdir(parents=True)
    (boot / "extlinux/extlinux.conf").write_text(config)
    for path, name in [
        (kernel, "zImage"),
        (initrd, "ramdisk.img"),
        (blob, "board.dtb"),
    ]:
        shutil.copyfile(path, boot / name)
    fs = out / "boot.ext2"
    subprocess.run(
        [
            "mke2fs",
            "-q",
            "-t",
            "ext2",
            "-b",
            "4096",
            "-L",
            "DL9BOOT",
            "-d",
            boot,
            fs,
            "96M",
        ],
        check=True,
    )
    subprocess.run(["e2fsck", "-fn", fs], check=True)
    data = out / "labdata.ext4"
    # Keep the feature set compatible with Linux 4.4 and reserve no root blocks.
    subprocess.run(
        [
            "mke2fs",
            "-q",
            "-t",
            "ext4",
            "-b",
            "4096",
            "-m",
            "0",
            "-O",
            "none,has_journal,extent,uninit_bg,dir_index,filetype,flex_bg,sparse_super,large_file,ext_attr,extra_isize",
            "-L",
            "dl9labdata",
            data,
            f"{DATA_MIB}M",
        ],
        check=True,
    )
    subprocess.run(["e2fsck", "-fn", data], check=True)
    image = out / "SD-EXPERIMENTAL.img"
    with image.open("xb") as f:
        f.truncate(DISK_SIZE + extra_size)
    subprocess.run(
        [
            "sgdisk",
            "-n",
            "1:32768:229375",
            "-c",
            "1:boot",
            "-A",
            "1:set:2",
            "-n",
            "2:229376:+3072M",
            "-c",
            "2:system",
            "-n",
            f"3:{DATA_START // 512}:+{DATA_MIB}M",
            "-c",
            "3:dl9labdata",
            *partitions,
            image,
        ],
        check=True,
    )
    with image.open("r+b") as f:
        for path, start in [
            (uboot, 32768),
            (fs, BOOT_START),
            (system, SYSTEM_START),
            (data, DATA_START),
            *copies,
        ]:
            print(path.name, copy_at(f, path, start), flush=True)
        os.fsync(f.fileno())
    subprocess.run(["sgdisk", "-v", image], check=True)
    (out / "SHA256SUMS").write_text(sha(image) + "  " + image.name + "\n")
    return image


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("uboot", "kernel", "initrd", "blob", "ir", "system"):
        parser.add_argument(field, type=Path)
    parser.add_argument(
        "--radio", type=Path, help="Carpeta privada con módulo y firmware SSV"
    )
    parser.add_argument(
        "--apps", type=Path, help="Carpetas de APK locales para la partición OEM"
    )
    args = parser.parse_args()
    print(
        build(
            args.uboot,
            args.kernel,
            args.initrd,
            args.blob,
            args.ir,
            args.system,
            args.radio,
            args.apps,
        )
    )
