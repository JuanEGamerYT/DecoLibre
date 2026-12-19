"""Build a sanitized SD template from a public AOSP build in a new directory."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
import zlib

from preparar import MIB, SIZE, digest, inputs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools import ram_sd


def run(*args):
    subprocess.run(args, check=True)


def board(dt):
    path = Path("PIE.DTB")
    path.write_bytes(dt)
    for node in ["/dwmmc@30020000", "/nandc@30030000"]:
        run("fdtput", "-ts", path, node, "status", "disabled")
    run("fdtput", path, "/display-subsystem", "decolibre,initial-unblank")
    android = "/firmware/android"
    for sub, key, value in [
        ("", "compatible", "android,firmware"),
        ("", "boot_devices", "30000000.dwmmc"),
        ("/fstab", "compatible", "android,fstab"),
        ("/fstab/system", "compatible", "android,system"),
        ("/fstab/system", "dev", "/dev/block/by-name/system"),
        ("/fstab/system", "type", "ext4"),
        ("/fstab/system", "mnt_flags", "ro,barrier=1,inode_readahead_blks=8"),
        ("/fstab/system", "fsmgr_flags", "wait,verify"),
    ]:
        run("fdtput", "-p", "-ts", path, android + sub, key, value)
    tree = path.read_bytes()
    if len(tree) != 47188:
        raise ValueError("DTB")
    delta = []
    for pos in (0, 24000):
        enc = zlib.compressobj(level=9, zdict=dt[pos:pos+24000])
        delta.append((enc.compress(tree[pos:pos+24000]) + enc.flush()).hex())
    return tree, delta


def build(src, kernel, mt, out):
    os.umask(0o077)
    out.mkdir()
    os.chdir(out)
    prefix, dt = inputs(mt)
    tree, delta = board(dt)
    system = src / "system.img"
    init = src / "ramdisk.img"
    print(ram_sd.verify_system(system, init), flush=True)
    shutil.copyfile(kernel, "DL.KRN")
    for kind, source, name in [
        ("script", HERE / "boot.cmd", "BOOT.SCR"),
        ("ramdisk", init, "UINITRD"),
    ]:
        run("mkimage", "-A", "arm", "-O", "linux", "-T", kind, "-C", "none",
            "-a", "0", "-e", "0", "-n", "DecoLibre", "-d", source, name)
    run("mkfs.fat", "-C", "-F", "16", "-n", "DL03BOOT", "-h", "32768", "boot.fat", "98304")
    run("mcopy", "-i", "boot.fat", "DL.KRN", "PIE.DTB", "UINITRD", "BOOT.SCR", "::")
    run("fsck.fat", "-n", "boot.fat")
    boot = Path("boot.fat").read_bytes()
    if boot.count(tree) != 1:
        raise ValueError("DTB fragmentado")
    offset = 16 * MIB + boot.index(tree)
    run("mke2fs", "-q", "-t", "ext4", "-b", "4096", "-m", "0", "-O",
        "none,has_journal,extent,uninit_bg,dir_index,filetype,flex_bg,sparse_super,large_file,ext_attr,extra_isize",
        "-L", "dl9labdata", "data.ext4", "768M")
    run("e2fsck", "-fn", "data.ext4")
    image = Path("base.bin")
    with image.open("xb") as f:
        f.truncate(SIZE)
    run("sgdisk", "-n", "1:32768:229375", "-c", "1:boot", "-A", "1:set:2",
        "-n", "2:229376:+3072M", "-c", "2:system", "-n", "3:6520832:+768M",
        "-c", "3:dl9labdata", image)
    with image.open("r+b") as f:
        f.seek(32768)
        f.write(prefix)
        for path, start in [(Path("boot.fat"), 16), (system, 112), (Path("data.ext4"), 3184)]:
            ram_sd.copy_at(f, path, start * MIB)
    run("sgdisk", "-v", image)
    sha = digest(image)
    with image.open("r+b") as f:
        for start, data in [(32768, prefix), (offset, tree)]:
            f.seek(start)
            if f.read(len(data)) != data:
                raise ValueError("Sector inesperado")
            f.seek(start)
            f.write(bytes(len(data)))
    with zipfile.ZipFile("Aurora.dl", "x", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        z.write(image)
        z.writestr("mapa.json", json.dumps(dict(sha256=sha, offset=offset, delta=delta)))
    print(sha)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit("Uso: paquete.py directorio-AOSP zImage multitool-rk322x.xz salida-nueva")
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
