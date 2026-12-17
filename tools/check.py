"""Valida perfiles con Python 3 sin dependencias."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def label(value):
    require(isinstance(value, str) and value.strip() and
            len(value.encode("utf-16-le")) <= 64 and
            not re.search(r"[\x00-\x1f\x7f-\x9f]", value), "texto inválido")


def validate(p):
    require(isinstance(p, dict) and set(p) == {
        "version", "name", "title", "background", "accent", "columns", "tiles"
    }, "campos inválidos")
    require(type(p["version"]) is int and p["version"] == 1, "versión inválida")
    require(type(p["columns"]) is int and 2 <= p["columns"] <= 4, "columnas inválidas")
    for key in ("name", "title"):
        label(p[key])
    for key in ("background", "accent"):
        require(isinstance(p[key], str) and re.fullmatch("#[0-9A-Fa-f]{6}", p[key]), "color inválido")
    require(isinstance(p["tiles"], list) and 1 <= len(p["tiles"]) <= 12, "cantidad inválida")
    for tile in p["tiles"]:
        require(isinstance(tile, dict) and set(tile) == {"package", "label"}, "acceso inválido")
        label(tile["label"])
        pkg = tile["package"]
        require(isinstance(pkg, str) and len(pkg) <= 160 and pkg != "org.decolibre.home"
                and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", pkg),
                "paquete inválido")


def check(path):
    require(path.stat().st_size <= 16384, "máximo 16 KiB")
    validate(json.loads(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    files = list(map(Path, sys.argv[1:])) or sorted((ROOT / "profiles").glob("*.json"))
    if not files:
        sys.exit("Faltan perfiles")
    for file in files:
        try:
            check(file)
        except (ValueError, OSError, RecursionError) as error:
            sys.exit(f"{file} — {error}")
        print("OK", file.name)
