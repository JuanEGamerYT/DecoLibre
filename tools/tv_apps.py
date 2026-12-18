"""Build a private OEM image from explicit, authenticated local APK sets."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = {
    "netflix": ("com.netflix.ninja", "com.netflix.mediaclient"),
    "youtube": ("com.google.android.youtube.tv",),
    "tvbro": ("com.phlox.tvwebbrowser.gecko",),
    "spotify": ("com.spotify.tv.android",),
    "prime": ("com.amazon.amazonvideo.livingroom",),
    "hbo": ("com.wbd.stream",),
    "pluto": ("tv.pluto.android",),
}
# Release signatures checked against publisher Digital Asset Links and TV Bro v3.2.0.
PINS = {
    "com.netflix.ninja": "363863596ea99241eb71b1a985553aa604de3ea3c5f0c546742390e682164e6b",
    "com.spotify.tv.android": "fd450f5f94b9dba0ae7f6b19e0b512e041ea7fc2cc291b71737b319ba7f4b3d4",
    "com.amazon.amazonvideo.livingroom": "2f19adeb284eb36f7f07786152b9a1d14b21653203ad0b04ebbf9c73ab6d7625",
    "com.wbd.stream": "619cbb027b715560b843d15a5599f900485af1cd4294097811a77609bc8273a8",
    "tv.pluto.android": "29946c49261522d69e4daf1110b400d9341736be25517700a81ccbfde130e96c",
    "com.netflix.mediaclient": "363863596ea99241eb71b1a985553aa604de3ea3c5f0c546742390e682164e6b",
    "com.google.android.youtube.tv": "21199d112cece428c82cb0df221da24ff8674c7a982a83a17a970eec43305b4a",
    "com.phlox.tvwebbrowser.gecko": "5aa54ff8346c6aa7659cd6330a3f6fb3ca6971f67f2da42f90909024986f6540",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def inspect_apk(path, allowed, pins):
    require(path.is_file() and not path.is_symlink(), "APK regular requerido")
    meta = subprocess.check_output(
        ["aapt", "dump", "xmltree", path, "AndroidManifest.xml"],
        text=True,
        errors="replace",
    )
    attrs = dict(re.findall(r'^[ ]+A: (package|split)="([^"]+)"', meta, re.MULTILINE))
    name = attrs.get("package")
    require(name in allowed, "Paquete inesperado")
    sdk = re.search(
        r"android:minSdkVersion\(0x0101020c\)=\(type 0x10\)(0x[0-9a-f]+)", meta
    )
    require(
        (sdk and int(sdk[1], 16) <= 28)
        or (not sdk and "split" in attrs and "android:minSdkVersion" not in meta),
        "Requiere otra API",
    )
    version = re.search(
        r"android:versionCode\(0x0101021b\)=\(type 0x10\)(0x[0-9a-f]+)", meta
    )
    require(version, "Falta versionCode")
    signatures = subprocess.check_output(
        [
            "apksigner",
            "verify",
            "--min-sdk-version",
            "28",
            "--max-sdk-version",
            "28",
            "--print-certs",
            path,
        ],
        text=True,
    )
    certs = re.findall(
        r"^Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})$",
        signatures,
        re.MULTILINE,
    )
    require(
        len(certs) == 1 and pins.get(name) == certs[0],
        "Firma sin referencia verificada para " + name,
    )
    return name, int(version[1], 16), attrs.get("split", "")


def stage(folder, app, dest, pins):
    require(not folder.is_symlink(), "Carpeta enlazada")
    parts = sorted(folder.glob("*.apk"))
    require(parts and len(parts) <= 64, "Cantidad de APK")
    names = set()
    native = set()
    version = None
    for part in parts:
        pkg, code, split = inspect_apk(part, APPS[app], pins)
        if not version:
            version = (pkg, code)
        require(version == (pkg, code) and split not in names, "Partes incompatibles")
        require(
            not split or re.fullmatch(r"[a-zA-Z0-9_.]{1,128}", split), "Nombre de split"
        )
        names.add(split)
        base = dest / "app" / pkg
        base.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(
            part, base / ("split_" + split + ".apk" if split else "base.apk")
        )
        with zipfile.ZipFile(part) as z:
            for item in z.infolist():
                m = re.fullmatch(r"lib/([^/]+)/([a-zA-Z0-9._+-]+\.so)", item.filename)
                if not m:
                    continue
                native.add(m[1])
                if m[1] != "armeabi-v7a":
                    continue
                libs = base / "lib/arm"
                libs.mkdir(parents=True, exist_ok=True)
                require(item.file_size <= 256 * 1024**2, "Biblioteca demasiado grande")
                with z.open(item) as src, (libs / m[2]).open("xb") as out:
                    shutil.copyfileobj(src, out)
    require(
        "" in names and (not native or "armeabi-v7a" in native), "Falta base o ARMv7"
    )
    return {"package": version[0], "version": version[1], "parts": len(parts)}


def build(source, pins):
    parent = ROOT / "local"
    parent.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=parent, prefix="apps-"))
    tree = out / "root"
    report = {}
    for key in APPS:
        if (source / key).is_dir():
            report[key] = stage(source / key, key, tree, pins)
    require(report, "Sin paquetes")
    for path in [tree, *tree.rglob("*")]:
        path.chmod(0o755 if path.is_dir() else 0o644)
    size = sum(p.stat().st_size for p in tree.rglob("*") if p.is_file())
    mib = max(512, ((size + (128 << 20)) // (128 << 20) + 1) * 128)
    require(mib <= 2048, "Capacidad excedida")
    img = out / "oem.ext4"
    subprocess.run(
        [
            "mke2fs",
            "-q",
            "-t",
            "ext4",
            "-b",
            "4096",
            "-m",
            "0",
            "-O",
            "none,extent,dir_index,filetype,flex_bg,sparse_super,large_file,ext_attr,extra_isize",
            "-L",
            "dl9apps",
            "-d",
            tree,
            img,
            f"{mib}M",
        ],
        check=True,
    )
    subprocess.run(["e2fsck", "-fn", img], check=True)
    with img.open("rb") as f:
        report["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    (out / "apps.json").write_text(json.dumps(report, indent=2) + "\n")
    return img


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    args = cli.parse_args()
    print(build(args.source, PINS))
