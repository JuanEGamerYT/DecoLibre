"""Static checks for a raw ext4 system.img and optional local ARM libraries."""

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


def run(*args, cwd=None):
    return subprocess.run(
        args,
        cwd=cwd,
        env=dict(os.environ, LC_ALL="C"),
        capture_output=True,
        text=True,
        errors="replace",
        check=True,
        timeout=30,
    ).stdout


def screen(props, vendor, su, home, size):
    flags = []
    for prop, want in {
        "ro.build.version.sdk": "28",
        "ro.product.cpu.abi": "armeabi-v7a",
        "ro.build.type": "user",
        "ro.build.characteristics": "tv",
    }.items():
        if props.get(prop) != want:
            flags.append(prop + "=" + props.get(prop, "?"))
    if props.get("ro.treble.enabled") == "true":
        flags.append("Treble")
    if not vendor:
        flags.append("vendor ausente o externo")
    if su:
        flags.append("su presente")
    if not home:
        flags.append("falta DecoLibre9Home")
    if not 0 < size <= 3221225472:
        flags.append("tamaño")
    return flags


def symbols(path):
    need = set()
    exports = set()
    for line in run("readelf", "--dyn-syms", "-W", path).splitlines():
        cols = line.split()
        if len(cols) < 8 or not cols[0][:-1].isdigit():
            continue
        name = cols[7].split("@")[0]
        if cols[6] == "UND":
            if cols[4] == "GLOBAL":
                need.add(name)
        elif cols[4] in ("GLOBAL", "WEAK"):
            exports.add(name)
    return need, exports


def deps(path):
    names = re.findall(r"\(NEEDED\).*?\[(.*?)\]", run("readelf", "-dW", path))
    if any(not re.fullmatch(r"[A-Za-z0-9_+.@-]+\.so", name) for name in names):
        raise ValueError("Nombre ELF inesperado")
    return set(names)


def compare(lib, fs):
    paths = sorted(lib.rglob("*.so"))
    if not paths:
        raise ValueError("Sin bibliotecas .so")
    report = {}
    cache = {}
    with tempfile.TemporaryDirectory() as tmp:

        def resolve(dep):
            if dep not in cache:
                dest = Path(tmp) / dep
                fs("dump /lib/" + dep + " " + dep, cwd=tmp)
                if not dest.is_file() and (lib / dep).is_file():
                    dest = lib / dep
                cache[dep] = (symbols(dest)[1], deps(dest)) if dest.is_file() else None
            return cache[dep]

        for path in paths:
            required, _ = symbols(path)
            missing = set()
            seen = set()
            pending = deps(path)
            direct = None
            while pending:
                group = pending - seen
                seen.update(group)
                pending = set()
                for dep in group:
                    provider = resolve(dep)
                    if provider is None:
                        missing.add(dep)
                    else:
                        required -= provider[0]
                        pending.update(provider[1])
                if direct is None:
                    direct = sorted(required)
            report[str(path.relative_to(lib))] = {
                "missing": sorted(missing),
                "unresolved_direct": direct if direct is not None else sorted(required),
                "unresolved": sorted(required),
            }
    return report


def audit(image, lib=None):
    image = image.resolve(strict=True)
    if not image.is_file():
        raise ValueError("Se requiere una imagen local")

    def fs(cmd, cwd=None):
        return run("debugfs", "-R", cmd, image, cwd=cwd)

    props = dict(
        line.split("=", 1)
        for line in fs("cat /build.prop").splitlines()
        if line.startswith("ro.") and "=" in line
    )
    if not props:
        raise ValueError("Sin /build.prop. Revisar formato ext4 sin sparse.")
    flags = screen(
        props,
        "Type: directory" in fs("stat /vendor"),
        any("Inode:" in fs("stat /" + folder + "/su") for folder in ("bin", "xbin")),
        "Type: regular" in fs("stat /app/DecoLibre9Home/DecoLibre9Home.apk") or "Type: regular" in fs("stat /priv-app/DecoLibre9Home/DecoLibre9Home.apk"),
        image.stat().st_size,
    )
    result = {"reject": flags, "boot_verified": False}
    if lib:
        result["libraries"] = compare(lib.resolve(strict=True), fs)
        if any(
            row["missing"] or row["unresolved"] for row in result["libraries"].values()
        ):
            flags.append("dependencias ELF pendientes")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--lib", type=Path)
    args = parser.parse_args()
    report = audit(args.image, args.lib)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(2 if report["reject"] else 0)
