"""Stage Pie's 32-bit DRM service and trace HWC in a disposable LAB checkout."""
from hashlib import sha256
from pathlib import Path
import sys

LOADER = Path("hardware/interfaces/graphics/composer/2.1/utils/passthrough/include/composer-passthrough/2.1/HwcLoader.h")
LOADER_SHA = "e8bb9c65f12adaaa4da702711b060140e0d83b6e0f30c79ffe1532598cac96f0"
DRM = Path("hardware/interfaces/drm/1.0/default")
PRODUCT = Path("device/decolibre/pie/decolibre9_arm.mk")
SERVICE = "android.hardware.drm@1.0-service"
IMPL = "android.hardware.drm@1.0-impl"


def instrument(header):
    # Keep the standard HWC fallback and return codes intact.
    for operation, line in [
        ("hwcomposer", "int error = hw_get_module(HWC_HARDWARE_MODULE_ID, &module);"),
        ("gralloc", "error = hw_get_module(GRALLOC_HARDWARE_MODULE_ID, &module);"),
        ("framebuffer", "int error = framebuffer_open(module, &device);"),
        ("device", "int error = module->methods->open(module, HWC_HARDWARE_COMPOSER, &device);"),
    ]:
        if header.count(line) != 1:
            raise ValueError(operation)
        indent = " " * (12 if operation == "gralloc" else 8)
        header = header.replace(line, line + '\n' + indent +
                                f'ALOGI("DLMedia {operation} rc=%d", error);')
        if operation in ("hwcomposer", "gralloc"):
            detail = (f'if (!error && module && module->name) ALOGI("DLMedia {operation} '
                      'module=%s", module->name);')
        elif operation == "framebuffer":
            detail = ('if (!error && device) ALOGI("DLMedia fb=%ux%u stride=%u format=%d", '
                      'unsigned(device->width), unsigned(device->height), unsigned(device->stride), int(device->format));')
        else:
            continue
        trace = f'ALOGI("DLMedia {operation} rc=%d", error);'
        header = header.replace(trace, trace + '\n' + indent + detail)
    return header


def stage(tree):
    loader = tree / LOADER
    product = tree / PRODUCT
    text = product.read_text()
    if SERVICE in text or "gralloc.default" not in text or "ro.hardware.egl=swiftshader" not in text:
        raise ValueError("Se requiere un producto de laboratorio sin modificar")
    if sha256(loader.read_bytes()).hexdigest() != LOADER_SHA:
        raise ValueError("HwcLoader.h distinto al de Pie r61")
    src = tree / DRM
    mk = (src / "Android.mk").read_text()
    for name in (SERVICE, IMPL):
        if f"LOCAL_MODULE := {name}" not in mk.splitlines():
            raise ValueError(name)
    if f"/vendor/bin/hw/{SERVICE}" not in (src / (SERVICE + ".rc")).read_text():
        raise ValueError("Ruta del servicio DRM inesperada")
    traced = instrument(loader.read_text())
    if traced.count("#include <log/log.h>") != 1:
        raise ValueError("Falta la cabecera de log del compositor")
    if (loader.parent / "mali_diag.h").exists():
        raise ValueError("Ya existe el diagnóstico Mali")
    diagnostic = Path(__file__).resolve().parents[1] / "media-lab/mali_diag.h"
    (loader.parent / "mali_diag.h").write_bytes(diagnostic.read_bytes())
    traced = traced.replace("#include <log/log.h>", """#include <log/log.h>
#define DL_GPU_LOG(fmt, ...) ALOGI("DLMedia " fmt, __VA_ARGS__)
#include "mali_diag.h"
#undef DL_GPU_LOG""")
    for name in ("gralloc", "framebuffer"):
        trace = f'ALOGI("DLMedia {name} rc=%d", error);'
        if traced.count(trace) != 1:
            raise ValueError(name)
        traced = traced.replace(trace, trace + " if (error) dlMaliDiagnostics();")
    loader.write_text(traced)
    product.write_text(text + f"\n# Media lab, Pie 32-bit. ClearKey only.\nPRODUCT_PACKAGES += {SERVICE} {IMPL}\n")


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
