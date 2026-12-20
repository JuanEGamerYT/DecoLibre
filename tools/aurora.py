"""Stage Aurora in a disposable Pie r61 non-Treble checkout after media_lab."""
from pathlib import Path
from hashlib import sha256
import shutil
import sys

SRC = Path(__file__).resolve().parents[1] / "aurora"
TV = Path("packages/apps/TvSettings/Settings")
JAVA = TV / "src/com/android/tv/settings"
PLAYBACK = Path("frameworks/base/services/core/java/com/android/server/hdmi/HdmiCecLocalDevicePlayback.java")
AUDIO = Path("frameworks/base/services/core/java/com/android/server/audio/AudioService.java")
HDMI_LOOKUP = "mHdmiManager = mContext.getSystemService(HdmiControlManager.class);"
HDMI_GUARD = """
        }
        // The feature can exist without a working CEC HAL. Keep audio booting.
        if (mHdmiManager != null) {"""
DEVELOPMENT = JAVA / "system/development/DevelopmentFragment.java"
USB_LOOKUP = "UsbManager manager = (UsbManager) getActivity().getSystemService(Context.USB_SERVICE);"
USB_GUARD = """
            // Host-only TV boxes may have no USB gadget service.
            if (manager == null) {
                mUsbConfiguration.setVisible(false);
                return;
            }"""
HASHES = {
    DEVELOPMENT: "a2a320871fa6b0724633707d66de4e2bb5101de2fb029a256763843e318a3e9b",
    AUDIO: "4ef75a1e04d5256025bc8c114fa262b21d7867f5c75b33598bebbacdac8a0858",
    TV / "AndroidManifest.xml": "2cc8b96c5a61b36f0edaf8cb6e2e7faaefbd1de01ef07b7dc0eb673881bbbdc1",
    JAVA / "MainFragment.java": "e083d489ca88342ca08f3eeadaa8e446cbdefe8c08b0ef469a22949d65b70275",
    PLAYBACK: "13f62b8b11e464eccc83c229e3455234343e3e773624e3b5c4fd5408126c27b7",
}
PREF = """
        if (!isRestricted()) {
            Preference display = new Preference(getPreferenceManager().getContext());
            display.setKey("decolibre_hdmi");
            display.setTitle("Pantalla y HDMI");
            display.setSummary("Resolución, detección automática y HDMI-CEC");
            display.setOrder(2);
            display.setIntent(new Intent(getContext(), AuroraDisplay.class));
            getPreferenceScreen().addPreference(display);
            Preference memory = new Preference(getPreferenceManager().getContext());
            memory.setKey("decolibre_memory");
            memory.setTitle("Memoria");
            memory.setSummary("RAM disponible y tamaño de zRAM");
            memory.setOrder(3);
            memory.setIntent(new Intent(getContext(), AuroraMemory.class));
            getPreferenceScreen().addPreference(memory);
        }"""
WAKE = """
        if ((reason == HdmiControlService.INITIATED_BY_BOOT_UP
                || reason == HdmiControlService.INITIATED_BY_SCREEN_ON)
                && mService.readBooleanSetting("decolibre_one_touch", false)) {
            oneTouchPlay(new IHdmiControlCallback.Stub() {
                @Override public void onComplete(int result) {
                    Slog.i(TAG, "Aurora One Touch Play result=" + result);
                }
            });
        }"""


def stage(tree):
    product = tree / "device/decolibre/pie"
    mk = product / "decolibre9_arm.mk"
    dest = product / "aurora"
    if "android.hardware.drm@1.0-service" not in mk.read_text():
        raise ValueError("Falta la base multimedia Pie")
    for rel, digest in HASHES.items():
        if sha256((tree / rel).read_bytes()).hexdigest() != digest:
            raise ValueError(str(rel))
    patches = [
        (AUDIO, HDMI_LOOKUP, HDMI_GUARD),
        (DEVELOPMENT, USB_LOOKUP, USB_GUARD),
        (TV / "AndroidManifest.xml", "</application>",
         '    <activity android:name=".AuroraDisplay" android:exported="false" '
         'android:screenOrientation="landscape" android:label="Pantalla y HDMI" />'
         '<activity android:name=".AuroraMemory" android:exported="false" '
         'android:screenOrientation="landscape" android:label="Memoria" />\n    </application>'),
        (JAVA / "MainFragment.java", "setPreferencesFromResource(R.xml.main_prefs, null);", PREF),
        (PLAYBACK, "startQueuedActions();", WAKE),
    ]
    edits = {}
    for rel, anchor, change in patches:
        text = (tree / rel).read_text()
        if text.count(anchor) != 1:
            raise ValueError(str(rel))
        edits[rel] = text.replace(anchor, change if anchor == "</application>" else anchor + change)
    policy = product / "sepolicy"
    if any(p.exists() for p in (dest, policy / "file_contexts", policy / "aurora.te",
                                tree / JAVA / "AuroraDisplay.java", tree / JAVA / "AuroraMemory.java")):
        raise ValueError("Se requiere un árbol de trabajo limpio")
    dest.mkdir()
    for name in ("Android.bp", "display.c", "cec.c", "preview.h", "edid.h", "memory.rc", "fstab.dl256", "fstab.dl512", "fstab.dl1024", "fstab.dl2048", "dlhdmi.rc", "ueventd.rk30board.rc"):
        shutil.copyfile(SRC / name, dest / name)
    for name in ("file_contexts", "aurora.te"):
        shutil.copyfile(SRC / name, policy / name)
    shutil.copyfile(SRC / "AuroraDisplay.java", tree / JAVA / "AuroraDisplay.java")
    shutil.copyfile(SRC / "AuroraMemory.java", tree / JAVA / "AuroraMemory.java")
    for rel, text in edits.items():
        (tree / rel).write_text(text)
    mk.write_text(mk.read_text() + "\n" + (SRC / "aurora.mk").read_text())


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
