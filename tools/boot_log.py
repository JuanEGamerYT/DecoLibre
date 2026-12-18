"""Check a single fresh, private QEMU serial log. Never infer physical boot."""

import sys
from pathlib import Path


def issues(log):
    failures = []
    cursor = 0
    for step in (
        "init first stage started!",
        "Enabling dm-verity for system",
        "__mount(source=/dev/block/dm-0,target=/system,type=ext4)=0: Success",
        "init second stage started!",
        "EXT4-fs (vda3): mounted filesystem",
        "starting service 'vendor.keymaster-4-0'",
        "starting service 'zygote'",
        "processing action (sys.boot_completed=1)",
    ):
        found = log.find(step, cursor)
        if found < 0:
            failures.append("Falta " + step)
        else:
            cursor = found + len(step)
    for component in ("keystore", "surfaceflinger", "vendor.hwcomposer-2-1"):
        if log.count(f"starting service '{component}'") != 1:
            failures.append("Inicio ausente o repetido " + component)
    for marker in ["Kernel panic", "dm-verity device corrupted", "permissive=1"]:
        if marker in log:
            failures.append(marker)
    for service in ("zygote", "surfaceflinger", "keystore", "vendor.hwcomposer-2-1"):
        if f"Service '{service}' (pid " in log:
            failures.append("Terminó " + service)
    return failures


if __name__ == "__main__":
    errors = issues(Path(sys.argv[1]).read_text(errors="replace"))
    for error in errors:
        print(error)
    if errors:
        sys.exit(1)
    print("Arranque virtual registrado. Faltan las pruebas de la placa.")
