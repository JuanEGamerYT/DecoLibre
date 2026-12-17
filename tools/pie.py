"""Stage the Android 9 ARM TV product. No writes to any device."""

import argparse
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

if __package__:
    from . import aosp_tv
else:
    import aosp_tv

ROOT = aosp_tv.ROOT
TARGET = Path("device/decolibre/pie")
BASE = {
    "build/make/core/envsetup.mk": "983ba0c6906986cdff6042f90af17be89cb68a3830c415fed301cd65df874987",
    "build/make/core/config.mk": "6a3b2f8495e09313378c1a29b6069003cde07cc885e5bb2eb034982b75c268be",
    "device/google/atv/products/atv_base.mk": "99660b0dd05b0ae766a38f78abdd0841eb3801281ca77eb7ff40d0c9a517daa3",
    "build/make/target/product/go_defaults_common.mk": "2ab9c37e8891152d5cf632865e9143736852b7ffd0eeb3550dedc217a71e3248",
}


def files():
    yield (
        Path("r329q_v81/BoardConfig.mk"),
        (ROOT / "system/pie/BoardConfig.mk.in").read_bytes(),
    )
    for name in ("AndroidProducts.mk", "Android.mk", "decolibre9_arm.mk"):
        yield Path(name), (ROOT / "system/pie" / (name + ".in")).read_bytes()
    for src, rel in aosp_tv.inputs():
        if rel.suffix in (".mk", ".bp"):
            continue
        if src.resolve() != src:
            raise ValueError("Enlace de entrada inesperado")
        data = src.read_bytes()
        if rel.name == "AndroidManifest.xml":
            ns = "http://schemas.android.com/apk/res/android"
            ET.register_namespace("android", ns)
            manifest = ET.fromstring(data)
            for child in manifest.findall("queries"):
                manifest.remove(child)
            manifest.find("uses-sdk").set("{" + ns + "}targetSdkVersion", "28")
            data = ET.tostring(manifest, encoding="utf-8")
        yield rel, data


def stage(tree):
    tree = tree.resolve()
    for name, sha in BASE.items():
        if hashlib.sha256((tree / name).read_bytes()).hexdigest() != sha:
            raise ValueError("Se requiere android-9.0.0_r61 en " + name)
    dest = tree / TARGET
    if dest.resolve() != dest:
        raise ValueError("Destino con enlaces")
    contents = dict(files())
    if dest.exists():
        if (
            any(p.is_symlink() for p in dest.rglob("*"))
            or {
                p.relative_to(dest): p.read_bytes()
                for p in dest.rglob("*")
                if p.is_file()
            }
            != contents
        ):
            raise FileExistsError("Producto local diferente en " + str(dest))
        return dest
    dest.mkdir(parents=True)
    for path, data in contents.items():
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        (dest / path).write_bytes(data)
    return dest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("aosp", type=Path)
    print(stage(cli.parse_args().aosp))
