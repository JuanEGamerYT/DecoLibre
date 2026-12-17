"""Static import/export comparison. Does not load or execute any module."""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def symbols(path, module):
    proc = subprocess.Popen(
        ["readelf", "-Ws", str(path)],
        stdout=subprocess.PIPE,
        text=True,
        env=dict(os.environ, LC_ALL="C"),
    )
    names = set()
    for line in proc.stdout:
        fields = line.split()
        if len(fields) != 8:
            continue
        if module and fields[6] == "UND" and fields[4] == "GLOBAL":
            names.add(fields[-1])
        if not module and fields[-1].startswith("__ksymtab_") and fields[6] != "UND":
            names.add(fields[-1][len("__ksymtab_") :])
    if proc.wait() != 0 or not names:
        raise ValueError(f"No se encontraron símbolos en {path}")
    return names


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("inventory", type=Path)
    cli.add_argument("vmlinux", type=Path)
    args = cli.parse_args()
    expected = json.loads((ROOT / "boards/r329q-v8.1/reference.json").read_text())[
        "sha256"
    ]
    exported = symbols(args.vmlinux, False)
    incomplete = False
    for name in ("ssv6x5x", "vcodec_service"):
        key = f"/system/lib/modules/{name}.ko"
        path = args.inventory / key.lstrip("/")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[key]:
            raise ValueError(f"Módulo distinto del perfil de referencia: {name}")
        imports = symbols(path, True)
        missing = imports - exported
        print(name, len(imports), "símbolos requeridos,", len(missing), "ausentes")
        if missing:
            incomplete = True
            print(*sorted(missing))
    print(
        "Comparación por nombre. No verifica firmas, tipos, diseño de estructuras o ejecución."
    )
    return 2 if incomplete else 0


if __name__ == "__main__":
    raise SystemExit(main())
