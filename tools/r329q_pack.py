"""Empaquetado local de laboratorio, sin acceso al deco ni a la microSD."""

import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = "9ead5f3cbd6e0abd0ac70002205993c953c227ea"
TOOLS = {
    "mkkrnlimg": "139420880402784c239ccae256e61027b6553d708ac7f64f40b65a2554c2827e",
    "resource_tool": "d565a15c6c95871b762fc3599ef37bdbc4de63f6190f4f889b25ac335266b9e4",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def crc_rockchip(payload):
    table = []
    for value in range(256):
        n = value << 24
        for _ in range(8):
            n = ((n << 1) ^ (0x04C10DB7 if n & 0x80000000 else 0)) & 0xFFFFFFFF
        table.append(n)
    crc = 0
    for byte in payload:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ table[(crc >> 24) ^ byte]
    return crc


def check_kernel(image, source):
    require(source[36:40] == bytes.fromhex("18286f01"), "Cabecera zImage ARM")
    require(image[:8] == struct.pack("<4sI", b"KRNL", len(source)), "Cabecera KRNL")
    require(image[8:-4] == source, "Contenido del kernel")
    require(image[-4:] == struct.pack("<I", crc_rockchip(source)), "CRC del kernel")


def main():
    local = ROOT / "local"
    lab = local / "r329q-lab"
    raw = local / "rk310/out/arch/arm/boot/zImage"
    tree = lab / "r329q-lab.dtb"
    require(raw.is_file() and tree.is_file(), "Compilá el kernel y el árbol primero")
    comparison = json.loads((lab / "comparison.json").read_text())
    report = comparison["r329q-lab"]
    require(
        hashlib.sha256(tree.read_bytes()).hexdigest() == comparison["dtb_sha256"],
        "DTB cambiado",
    )
    require(len(report) == 44 and all(report.values()), "Revisar comparación")
    out = Path(tempfile.mkdtemp(dir=local, prefix="prueba-sin-instalar-"))

    def run(*args):
        subprocess.run(args, cwd=out, check=True)

    for tool, digest in TOOLS.items():
        url = f"https://raw.githubusercontent.com/rockchip-linux/kernel/{REV}/scripts/{tool}.c"
        src = out / (tool + ".c")
        run("curl", "-fsSL", "--retry", "2", url, "-o", src)
        require(hashlib.sha256(src.read_bytes()).hexdigest() == digest, tool)
        run("cc", "-O2", "-o", tool, src)
    (out / "rk-kernel.dtb").write_bytes(tree.read_bytes())
    run("./resource_tool", "--pack", "rk-kernel.dtb")
    run("./resource_tool", "--unpack", "verify")
    require((out / "verify/rk-kernel.dtb").read_bytes() == tree.read_bytes(), "DTB")
    run("./mkkrnlimg", raw, "kernel.img")
    check_kernel((out / "kernel.img").read_bytes(), raw.read_bytes())
    parts = json.loads((ROOT / "boards/r329q-v8.1/reference.json").read_text())[
        "partitions"
    ]
    lines = []
    for name in ("kernel", "resource"):
        size = (
            parts["/dev/block/platform/30020000.rksdmmc/by-name/" + name]["sectors"]
            * 512
        )
        path = out / (name + ".img")
        data = path.read_bytes()
        require(0 < len(data) <= size, "Tamaño de " + name)
        lines.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
        print(path.name, len(data), "/", size, "bytes")
    (out / "SHA256SUMS").write_text("".join(lines))
    print(out, "Solo laboratorio. Sin Android, instalador ni arranque verificado.")


if __name__ == "__main__":
    main()
