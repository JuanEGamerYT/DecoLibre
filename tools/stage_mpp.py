"""Prepare the pinned MPP source for the RK3228A lab. No binaries are loaded."""
import argparse
import hashlib
import re
import tarfile
import tempfile
from pathlib import Path

COMMIT = "aa16300bc41e713432b3c97edfc334d7ae9a50ba"
DIGEST = "b3eca1ec683d640a15bc2bd2a2d72ddeb2099c1fea0d2507f10e9a8f8f870771"
ROOT = Path(__file__).resolve().parents[1]
MATCH = "static const MppSocInfo *check_soc_info(const char *soc_name)\n{\n"
FIX = '''    /* DecoLibre R329Q V8.1: retain the first, exact compatible.
     * The second string names a different chip as a kernel fallback. */
    if (!strcmp(soc_name, "rockchip,rk3228a-box rockchip,rk3229"))
        soc_name = "rockchip,rk3228";
'''


def adjust(text):
    if text.count(MATCH) != 1 or FIX in text or '"rk3228"' not in text:
        raise ValueError("Unexpected MPP table")
    return text.replace(MATCH, MATCH + FIX)


def stage(archive):
    local = ROOT / "local"
    local.mkdir(exist_ok=True)
    with archive.open("rb") as src:
        if hashlib.sha256(src.read()).hexdigest() != DIGEST:
            raise ValueError("Unexpected MPP archive")
        src.seek(0)
        dest = Path(tempfile.mkdtemp(prefix="mpp-", dir=local)) / "hardware/rockchip/libmpp"
        with tarfile.open(fileobj=src, mode="r:gz") as tf:
            for entry in tf:
                if not entry.isfile():
                    continue
                rel = Path(entry.name).relative_to("mpp-" + COMMIT)
                if ".." in rel.parts or rel.is_absolute():
                    raise ValueError(entry.name)
                path = dest / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as out:
                    out.write(tf.extractfile(entry).read())

    soc = dest / "osal/mpp_soc.c"
    soc.write_text(adjust(soc.read_text()))
    # Avoid executing git inside an extracted archive or reading the host history.
    bp = dest / "Android.bp"
    text = bp.read_text()
    start = text.index('genrule {\n    name: "mpp_version_header"')
    end = text.index('\n}', start) + 2
    text = text[:start] + text[end:]
    text = text.replace('    generated_headers: ["mpp_version_header"],', '')
    if "git log" in text or "mpp_version_header" in text:
        raise ValueError("Unexpected version generator")
    bp.write_text(text)
    version = (dest / "build/cmake/version.in").read_text()
    version = version.replace("@VERSION_INFO@", f'"DecoLibre MPP {COMMIT}"')
    version = version.replace("@VERSION_CNT@", "0")
    version = re.sub(r"@VERSION_HISTORY_\d+@", '""', version)
    if "@VERSION_" in version:
        raise ValueError("Incomplete version header")
    (dest / "mpp/version.h").write_text(version)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(stage(parser.parse_args().archive))
