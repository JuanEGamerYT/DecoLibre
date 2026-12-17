"""Prepare the Android 16 TV product without copying private or vendor files."""

import argparse
import filecmp
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = Path("device/decolibre/tv")


def inputs():
    for name in ("AndroidProducts.mk", "Android.bp", "decolibre_tv_arm.mk"):
        yield ROOT / "system/tv" / (name + ".in"), Path(name)
    yield ROOT / "system/media/bootanimation.zip", Path("bootanimation.zip")
    yield ROOT / "android/AndroidManifest.xml", Path("AndroidManifest.xml")
    for name in ("Home.java", "ChannelFeed.java"):
        yield ROOT / "android/src" / name, Path("src") / name
    for path in sorted((ROOT / "android/res").glob("drawable-*/*")):
        if path.suffix not in (".png", ".xml"):
            continue
        yield path, path.relative_to(ROOT / "android")
    for name in ("decolibre.json", "tv.json", "kanji.json"):
        yield ROOT / "profiles" / name, Path("assets/profiles") / name


def check_tree(tree):
    checks = {
        "device/google/atv/products/gsi_tv_base.mk": (
            "TvSampleLeanbackLauncher",
            "PRODUCT_CHARACTERISTICS := tv",
        ),
        "build/make/target/board/generic/BoardConfig.mk": (
            "TARGET_ARCH := arm\n",
            "armeabi-v7a",
        ),
        "build/make/target/board/BoardConfigGsiCommon.mk": (
            "TARGET_COPY_OUT_PRODUCT := system/product",
        ),
        "build/make/target/product/gsi_release.mk": ("BUILDING_GSI := true",),
    }
    for name, markers in checks.items():
        text = (tree / name).read_text()
        if not all(marker in text for marker in markers):
            raise ValueError("Revisar base de Android en " + name)


def stage(tree):
    check_tree(tree)
    dest = tree / PRODUCT
    if dest.resolve() != tree.resolve() / PRODUCT:
        raise ValueError("Destino con enlaces simbólicos")
    files = list(inputs())
    for src, rel in files:
        if (
            not src.is_file()
            or src.resolve() != src
            or rel.is_absolute()
            or ".." in rel.parts
        ):
            raise ValueError(str(src))
    if dest.exists():
        for src, rel in files:
            target = dest / rel
            if (
                target.resolve() != target
                or not target.is_file()
                or not filecmp.cmp(src, target, shallow=False)
            ):
                raise FileExistsError("Hay una versión local diferente en " + str(dest))
        return dest
    dest.mkdir(parents=True)
    for src, rel in files:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest / rel)
    return dest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("aosp", type=Path)
    print(stage(cli.parse_args().aosp.resolve()))
