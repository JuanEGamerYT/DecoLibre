"""Build a local boot archive, preserving Android init and its verity key."""

import gzip
import hashlib
import stat
import subprocess

MODULE_SHA = "1486bedad0355085639af7ba4b34d7857680f0643e9fbf10a49d81be5b9de106"
KERNEL_SHA = "04f4c84a9ac050b4edd5603e1ed7a6aa8a136cad57e57e3e6253c712e78af054"
FW_SHA = "4bf11aebbdb59cfbcc360827d6f3bf9742ae379c4397f7869b71771462bc1486"
APPS_RC = b"""
on fs
    wait /dev/block/by-name/dl9apps 10
    mount ext4 /dev/block/by-name/dl9apps /oem ro nosuid nodev noatime context=u:object_r:oemfs:s0
"""
# No MAC, credentials, forced regulatory domain or firmware version override.
WIFI_CFG = b"""firmware_path = /lib/firmware/
xtal_clock = 24
volt_regulator = 1
hw_cap_ampdu_rx = on
hw_cap_ampdu_tx = on
hw_cap_tdls = off
hw_cap_5ghz = off
use_wpa2_only = 1
hw_cap_p2p = off
directly_ack_low_threshold = 64
directly_ack_high_threshold = 512
online_reset = 0x00f
"""


def verified(path, digest):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Falta " + path.name)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Revisar la compilación de " + path.name)
    return data


def radio_files(directory, kernel):
    verified(kernel, KERNEL_SHA)
    module = directory / "ssv6x5x.ko"
    body = verified(module, MODULE_SHA)
    if b"sdio:c*v3030d3030*" not in body or b"vermagic=4.4.194 " not in body:
        raise ValueError("Radio o kernel incompatible")
    return {
        "lib": None,
        "lib/modules": None,
        "lib/firmware": None,
        "lib/modules/ssv6x5x.ko": body,
        "lib/firmware/ssv6x5x-sw.bin": verified(directory / "ssv6x5x-sw.bin", FW_SHA),
        "lib/firmware/ssv6x5x-wifi.cfg": WIFI_CFG,
    }


def record(name, content, ino):
    mode = stat.S_IFDIR | 0o755 if content is None else stat.S_IFREG | 0o644
    body = content or b""
    filename = name.encode() + b"\0"
    fields = (ino, mode, 0, 0, 1, 0, len(body), 0, 0, 0, 0, len(filename), 0)
    data = b"070701" + b"".join(f"{i:08x}".encode() for i in fields) + filename
    return data + b"\0" * (-len(data) % 4) + body + b"\0" * (-len(body) % 4)


def assemble(raw, rc, extras, apps):
    # Keep the original newc records byte-for-byte except the validated board rc.
    output = bytearray()
    pos = 0
    seen = set()
    while True:
        header = raw[pos : pos + 110]
        if len(header) != 110 or header[:6] != b"070701":
            raise ValueError("Archivo newc inválido")
        size = int(header[54:62], 16)
        length = int(header[94:102], 16)
        if not 0 < length <= 4096:
            raise ValueError("Nombre inválido")
        name = raw[pos + 110 : pos + 109 + length].decode().removeprefix("./")
        start = (pos + 110 + length + 3) & ~3
        end = (start + size + 3) & ~3
        if end > len(raw) or name in seen or name in extras:
            raise ValueError("Entrada duplicada o truncada")
        seen.add(name)
        if name == "TRAILER!!!":
            if any(raw[end:]):
                raise ValueError("Contenido adicional")
            break
        if name == "init.rk30board.rc":
            if raw[start : start + size] != rc:
                raise ValueError("Inicio diferente")
            output.extend(record(name, rc + (APPS_RC if apps else b""), 0x20000))
        else:
            output.extend(raw[pos:end])
        pos = end
    if "init.rk30board.rc" not in seen:
        raise ValueError("Falta inicio")
    for i, (name, body) in enumerate(extras.items(), 0x20001):
        output.extend(record(name, body, i))
    output.extend(record("TRAILER!!!", b"", 0))
    return bytes(output)


def write(initrd, rc, extras, apps, target):
    data = assemble(gzip.decompress(initrd.read_bytes()), rc, extras, apps)
    with target.open("xb") as out:
        out.write(gzip.compress(data, mtime=0))
    subprocess.run(
        ["cpio", "--quiet", "-it"], input=data, stdout=subprocess.DEVNULL, check=True
    )
