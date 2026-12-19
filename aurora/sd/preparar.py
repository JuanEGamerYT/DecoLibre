"""Assemble the V0.3 preview as a new file. No privilege or disk access needed."""
import hashlib
import json
import lzma
import os
from pathlib import Path
import sys
import tempfile
import zipfile
import zlib

MT = "8964182ebbccab55686766bf7b5a0f6a290f3e5a73df85e05fb1c0b5f385c5fc"
DT = "1726b4706d2ab4a401588578fd976bbcda19e2baef824f9dae1e06f6f316f9b5"
MIB = 1 << 20
SIZE = 3953 * MIB
OUT = "DecoLibre-Aurora-V0.3-R329Q.img"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(4 * MIB), b""):
            h.update(block)
    return h.hexdigest()


def inputs(path):
    if not path.is_file() or path.stat().st_size != 79228152 or digest(path) != MT:
        raise ValueError("Multitool incompatible. Revisá el SHA-256 y conservá el XZ.")
    with lzma.open(path) as f:
        prefix = f.read(16 * MIB)[32768:]
        f.seek(95821824)
        dt = f.read(46787)
    if hashlib.sha256(dt).hexdigest() != DT:
        raise ValueError("Árbol de hardware incorrecto")
    return prefix, dt


def assemble(pkg, mt, folder):
    output = folder / OUT
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    prefix, dt = inputs(mt)
    with zipfile.ZipFile(pkg) as z, tempfile.TemporaryDirectory(dir=folder) as tmp:
        info = json.loads(z.read("mapa.json"))
        tree = bytearray()
        for pos, delta in zip((0, 24000), info["delta"]):
            decoder = zlib.decompressobj(zdict=dt[pos:pos+24000])
            tree.extend(decoder.decompress(bytes.fromhex(delta), 25000))
            if not decoder.eof:
                raise ValueError("Parche incompleto")
        offset = info["offset"]
        if len(tree) != 47188 or not 16 * MIB <= offset <= 112 * MIB - len(tree):
            raise ValueError("Mapa de arranque incorrecto")
        image = Path(tmp) / OUT
        print("Generando la imagen en una carpeta temporal…", flush=True)
        with image.open("xb") as out, z.open("base.bin") as src:
            if z.getinfo("base.bin").file_size != SIZE:
                raise ValueError("Tamaño de imagen incorrecto")
            for block in iter(lambda: src.read(4 * MIB), b""):
                out.write(block)
            out.seek(32768)
            out.write(prefix)
            out.seek(offset)
            out.write(tree)
            out.flush()
            os.fsync(out.fileno())
        if digest(image) != info["sha256"]:
            raise ValueError("La suma final difiere. Descartando el temporal.")
        # Reserve the name exclusively before moving the verified file.
        with output.open("xb"):
            pass
        os.replace(image, output)
        print("Imagen verificada", output, info["sha256"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python preparar.py multitool-rk322x.xz")
    try:
        here = Path(__file__).resolve().parent
        assemble(here / "Aurora.dl", Path(sys.argv[1]), here)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, zlib.error) as error:
        sys.exit(f"No se generó la imagen. {error}")
