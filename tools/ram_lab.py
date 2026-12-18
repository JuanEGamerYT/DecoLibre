"""Stage a separate SD lab product in an ephemeral AOSP checkout."""

import hashlib
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1] / "boards/r329q-v8.1/pie/lab"
AUDIO_SHA = "a4fdc49616db72712c35a1299f02893cb6a156f0cb6aee963b2048ae37fbb641"


def audio(data):
    if hashlib.sha256(data).hexdigest() != AUDIO_SHA:
        raise ValueError("Expected Pie audio HAL")
    s = data.decode()
    s = s.replace(
        "#include <errno.h>", "#include <errno.h>\n#include <tinyalsa/asoundlib.h>"
    )
    s = s.replace(
        "    struct audio_stream_out stream;",
        "    struct audio_stream_out stream;\n    struct pcm *hdmi;",
    )
    s = s.replace(
        '    ALOGV("out_standby");',
        """    struct stub_stream_out *out = (struct stub_stream_out *)stream;
    if (out->hdmi) pcm_close(out->hdmi);
    out->hdmi = NULL;""",
    )
    s = s.replace(
        '    ALOGV("adev_close_output_stream...");', "    out_standby(&stream->common);"
    )
    s = s.replace("    return STUB_OUTPUT_BUFFER_MILLISECONDS;", "    return 40;")
    s = (
        s[: s.index("static ssize_t out_write(")]
        + (LAB / "hdmi.c.in").read_text()
        + s[s.index("static int out_get_render_position(") :]
    )
    s = s.replace(
        "    *stream_out = NULL;",
        """    *stream_out = NULL;
    if ((config->sample_rate && config->sample_rate != 48000) ||
        (config->channel_mask && config->channel_mask != AUDIO_CHANNEL_OUT_STEREO) ||
        (config->format && config->format != AUDIO_FORMAT_PCM_16_BIT)) {
        config->sample_rate = 48000;
        config->channel_mask = AUDIO_CHANNEL_OUT_STEREO;
        config->format = AUDIO_FORMAT_PCM_16_BIT;
        return -EINVAL;
    }""",
    )
    return s


def stage(tree):
    product = tree / "device/decolibre/pie"
    board = product / "r329q_v81/BoardConfig.mk"
    mk = product / "decolibre9_arm.mk"
    src = tree / "hardware/libhardware/modules/audio"
    text = audio((src / "audio_hw.c").read_bytes())
    bp = (src / "Android.bp").read_text()
    first = bp[bp.index("cc_library_shared {") :].split("\n}", 1)[0] + "\n}\n"
    module = (
        first.replace("audio.primary.default", "audio.primary.rk30board")
        .replace("audio_hw.c", "decolibre_hdmi.c")
        .replace('"liblog",', '"liblog", "libtinyalsa",')
    )
    if not all(
        x in module
        for x in ("audio.primary.rk30board", "decolibre_hdmi.c", "libtinyalsa")
    ):
        raise ValueError("Unexpected audio build file")
    (src / "decolibre_hdmi.c").write_text(text)
    (src / "Android.bp").write_text(bp + "\n" + module)
    (product / "init.rk30board.rc").write_bytes(
        (LAB / "init.rk30board.rc").read_bytes()
    )
    policy = (
        tree
        / "frameworks/av/services/audiopolicy/config/primary_audio_policy_configuration.xml"
    ).read_text()
    if policy.count('samplingRates="44100"') != 1:
        raise ValueError("Unexpected primary audio configuration")
    (product / "primary_audio_policy_configuration.xml").write_text(
        policy.replace('samplingRates="44100"', 'samplingRates="48000"')
    )
    policy_dir = product / "sepolicy"
    policy_dir.mkdir(exist_ok=True)
    (policy_dir / "swiftshader.te").write_bytes((LAB / "swiftshader.te").read_bytes())
    (policy_dir / "radio.te").write_bytes((LAB / "radio.te").read_bytes())
    for name in ("110b0030_pwm.kl", "wpa_supplicant.conf", "media_codecs.xml"):
        (product / name).write_bytes((LAB / name).read_bytes())
    board.write_text(
        board.read_text().replace(
            "TARGET_USERIMAGES_SPARSE_EXT_DISABLED := true",
            "TARGET_USERIMAGES_SPARSE_EXT_DISABLED := false",
        )
        + "\nTARGET_BOARD_HARDWARE := rk30board\nUSE_XML_AUDIO_POLICY_CONF := 1\n"
        + "BOARD_WPA_SUPPLICANT_DRIVER := NL80211\nWPA_SUPPLICANT_VERSION := VER_0_8_X\n"
        + "BOARD_VENDOR_SEPOLICY_DIRS += device/decolibre/pie/sepolicy\n"
    )
    mk.write_text(
        mk.read_text()
        + "\n"
        + (LAB / "ram.mk").read_text()
        + "\nPRODUCT_PACKAGES += audio.primary.rk30board\n"
    )


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
