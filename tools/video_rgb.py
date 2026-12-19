"""Select Pie's existing RGB565 path for software video on gralloc.default."""
from hashlib import sha256
from pathlib import Path
import sys

FILE = Path("frameworks/av/media/libstagefright/colorconversion/SoftwareRenderer.cpp")
SHA = "8aee29766511cd6cd91660163d8e58ced1246b75701762d95c047a98ae250528"
PRODUCT = Path("device/decolibre/pie/decolibre9_arm.mk")
ANCHOR = """            case OMX_TI_COLOR_FormatYUV420PackedSemiPlanar:
            {
                halFormat = HAL_PIXEL_FORMAT_YV12;"""
RGB = """            case OMX_TI_COLOR_FormatYUV420PackedSemiPlanar:
            {
                // gralloc.default rejects YV12. Keep the initial RGB565 choice
                // and let the existing ColorConverter handle 8-bit software output.
                if (property_get_bool("ro.decolibre.rgb565", false)) {
                    break;
                }
                halFormat = HAL_PIXEL_FORMAT_YV12;"""
RESET = "    if (halFormat == HAL_PIXEL_FORMAT_RGB_565) {"
PROP = "PRODUCT_PROPERTY_OVERRIDES += ro.decolibre.rgb565=true"


def patch(text):
    if text.count(ANCHOR) != 1 or text.count(RESET) != 1:
        raise ValueError("Selección de formato inesperada")
    # resetFormatIfChanged returns early for identical frames. A later change
    # must release the old converter even if the next format needs none.
    return text.replace(ANCHOR, RGB).replace(
        RESET, "    delete mConverter;\n    mConverter = NULL;\n" + RESET)


def stage(tree):
    product = tree / PRODUCT
    mk = product.read_text()
    if not all(word in mk for word in ("gralloc.default", "ro.hardware.egl=swiftshader",
                                       "hdmi_cec.rk30board")) or "ro.decolibre.rgb565" in mk:
        raise ValueError("Se requiere el producto Aurora con SwiftShader")
    renderer = tree / FILE
    source = renderer.read_bytes()
    if sha256(source).hexdigest() != SHA:
        raise ValueError("SoftwareRenderer.cpp distinto al de Pie r61")
    renderer.write_text(patch(source.decode()))
    product.write_text(mk + "\n" + PROP + "\n")


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
