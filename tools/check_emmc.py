"""Filtro estático para una fstab del diseño Rockchip 7.1 por nombre de partición."""
import json
from pathlib import Path
import sys

BOARD = json.loads((Path(__file__).resolve().parents[1] /
                    "boards/r329q-v8.1/board.json").read_text())
MOUNTS = {"/system": "system", "/data": "userdata", "/cache": "cache",
          "/metadata": "metadata", "/misc": "misc"}


def check_fstab(text):
    prefix = "/dev/block/platform/" + BOARD["emmc"] + "/by-name/"
    found = set()
    for number, raw in enumerate(text.splitlines(), 1):
        fields = raw.partition("#")[0].split()
        if not fields:
            continue
        if len(fields) != 5:
            raise ValueError(f"línea {number}, se esperaban cinco campos")
        source, mount, fs, options, flags = fields
        if mount not in MOUNTS or mount in found:
            raise ValueError(f"línea {number}, destino extra o duplicado {mount}")
        if source != prefix + MOUNTS[mount]:
            raise ValueError(f"línea {number}, origen incorrecto para {mount}")
        if mount == "/system" and ("ro" not in options.split(",") or "rw" in options.split(",")):
            raise ValueError("system debe montarse en solo lectura")
        found.add(mount)
    missing = sorted(set(MOUNTS) - found)
    if missing:
        raise ValueError("faltan " + ", ".join(missing))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 tools/check_emmc.py ARCHIVO_FSTAB")
    try:
        check_fstab(Path(sys.argv[1]).read_text())
    except (ValueError, OSError) as error:
        sys.exit(f"RECHAZADA — {error}")
    print("Rutas coherentes con la destino eMMC. Arranque e instalación sin verificar.")
