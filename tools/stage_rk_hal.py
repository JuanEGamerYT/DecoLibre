"""Prepare a separate, offline Rockchip Pie HAL source experiment."""

import argparse
import hashlib
import json
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "boards/r329q-v8.1/pie"


def change(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(path)
    path.write_text(text.replace(old, new))


def stage(cache):
    sources = json.loads((BOARD / "sources.json").read_text())
    for name, src in sources.items():
        archive = cache / (name + ".tar.gz")
        if hashlib.sha256(archive.read_bytes()).hexdigest() != src["sha256"]:
            raise ValueError(archive)
    local = ROOT / "local"
    local.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="pie-hal-", dir=local))
    for name, src in sources.items():
        prefix = "android_hardware_rockchip_" + name + "-" + src["commit"]
        with tarfile.open(cache / (name + ".tar.gz")) as tar:
            for entry in tar:
                if not entry.isfile():
                    continue
                path = Path(entry.name).relative_to(prefix)
                if ".." in path.parts or path.is_absolute():
                    raise ValueError(path)
                target = dest / "hardware/rockchip" / name / path
                target.parent.mkdir(exist_ok=True, parents=True)
                with target.open("xb") as f:
                    f.write(tar.extractfile(entry).read())
    hal = dest / "hardware/rockchip"
    change(
        hal / "libgralloc/Android.mk",
        "MALI_ARCHITECTURE_UTGARD := 0",
        "MALI_ARCHITECTURE_UTGARD := 1",
    )
    file = hal / "omx_il/osal/Rockchip_OSAL_SharedMemory.c"
    change(
        file,
        '    if (!access("/dev/ion", F_OK)) {',
        """    /* DecoLibre R329Q: select the DRM backend even when ION exists. */
#ifndef DECOLIBRE_R329Q_DRM
    if (!access("/dev/ion", F_OK)) {""",
    )
    change(
        file,
        '    } else {\n        IONClient = open("/dev/dri/card0", O_RDWR);',
        """    } else
#endif
    {
        IONClient = open("/dev/dri/card0", O_RDWR);""",
    )
    change(
        hal / "omx_il/osal/Android.mk", "-DUSE_DRM", "-DUSE_DRM -DDECOLIBRE_R329Q_DRM"
    )
    # The upstream setup script changes Git hooks and records the host user.
    change(
        hal / "omx_il/Android.mk",
        "$(info $(shell ($(LOCAL_PATH)/compile_setup.sh $(LOCAL_PATH))))",
        "# OMX_COMPILE_INFO generated offline",
    )
    commit = sources["omx_il"]["commit"]
    (hal / "omx_il/include/rockchip/git_info.h").write_text(
        f'#define OMX_COMPILE_INFO "DecoLibre OMX {commit}"\n'
    )
    return dest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    print(stage(p.parse_args().cache))
