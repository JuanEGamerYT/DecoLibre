"""Compare a private system inventory with a public Git tree, offline."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

REVISION = "50c7170ecb4bd907059db37f09f4767b301f2d15"


def compare(system, tree):
    if tree["sha"] != REVISION or tree["truncated"]:
        raise ValueError("Revisar la versión y la integridad del índice")
    blobs = {x["path"]: x["sha"] for x in tree["tree"] if x["type"] == "blob"}
    for path in sorted(system.rglob("*")):
        if path.is_symlink():
            raise ValueError("Enlace inesperado")
        if not path.is_file():
            continue
        name = path.relative_to(system).as_posix()
        expected = blobs.get("proprietary/" + name)
        if expected is None:
            yield name, "ausente"
            continue
        raw = path.read_bytes()
        header = f"blob {len(raw)}\0".encode()
        digest = hashlib.sha1(header + raw, usedforsecurity=False).hexdigest()
        yield name, "idéntico" if digest == expected else "distinto"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("inventory", type=Path)
    cli.add_argument("index", type=Path)
    args = cli.parse_args()
    results = dict(
        compare(args.inventory / "system", json.loads(args.index.read_text()))
    )
    if not results:
        raise ValueError("Falta inventario de system")
    for name, state in results.items():
        print(state, name)
    print(dict(Counter(results.values())))


if __name__ == "__main__":
    main()
