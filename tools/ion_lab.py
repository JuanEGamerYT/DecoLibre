"""Stage only the known R329Q allocator privately. Never touch the Android image."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ION = "2e19ed3a2e51fe8055be131e259e6e205e7482f98645ce2e37dae36557a5ecc9"
ALLOC = "43d84f513508c78665990af250823394f82a0f8bcf43999bdb3f45d27b17d621"


def rename_entry(data, expected, name):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("La biblioteca no corresponde al perfil R329Q verificado")
    if name not in (b"libkio.so", b"libkir.so"):
        raise ValueError("Nombre de laboratorio inválido")
    sections = int.from_bytes(data[32:36], "little")
    count = int.from_bytes(data[48:50], "little")
    strings = int.from_bytes(data[50:52], "little")
    if data[:6] != b"\x7fELF\x01\x01" or data[40:42] != b"4\x00" or data[46:48] != b"(\x00":
        raise ValueError("Se requiere ELF32 LE")

    def word(index, offset):
        start = sections + 40 * index + offset
        return int.from_bytes(data[start:start+4], "little")

    names = word(strings, 16)
    tables = [i for i in range(count) if data.startswith(b".dynstr\0", names + word(i, 0))]
    index, = tables
    start = word(index, 16)
    end = start + word(index, 20)
    table = data[start:end]
    if table.count(b"libion.so\0") != 1 or name in table:
        raise ValueError("Dependencias inesperadas")
    return data[:start] + table.replace(b"libion.so\0", name + b"\0") + data[end:]


def stage(ion, allocator, libc, cc, linker):
    # Only edit copies. Keep the system libion and all unrelated clients intact.
    private = rename_entry(ion.read_bytes(), ION, b"libkio.so")
    module = rename_entry(allocator.read_bytes(), ALLOC, b"libkir.so")
    root = ROOT / "local"
    root.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="ion-lab-", dir=root))
    (out / "hw").mkdir()
    (out / "libkio.so").write_bytes(private)
    (out / "hw/gralloc.rk30board.so").write_bytes(module)
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp) / "ion_open.o"
        subprocess.run([cc, "-Os", "-fPIC", "-c", ROOT / "media-lab/ion_open.c",
                        "-o", obj], check=True)
        subprocess.run([linker, "-shared", "--hash-style=both", "-z", "noexecstack",
                        "-z", "now", "-z", "relro", "-soname", "libkir.so",
                        "--no-as-needed", "--no-undefined", "-o", out / "libkir.so",
                        obj, out / "libkio.so", libc.resolve()], check=True)
    lib = out / "libkir.so"
    info = subprocess.check_output(["readelf", "-hWd", lib], text=True,
                                   env=dict(os.environ, LC_ALL="C"))
    if ("hard-float" in info or "TEXTREL" in info or "Machine:" not in info
            or not re.search(r"Machine:\s+ARM\b", info)
            or re.findall(r"Shared library: \[(.*?)\]", info) != ["libkio.so", "libc.so"]):
        raise ValueError("ABI o dependencias no válidas. Descartar el directorio local.")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("ion", "allocator", "libc"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--cc", default="armv7a-linux-androideabi28-clang")
    parser.add_argument("--ld", default="ld.lld")
    args = parser.parse_args()
    print(stage(args.ion, args.allocator, args.libc, args.cc, args.ld))
