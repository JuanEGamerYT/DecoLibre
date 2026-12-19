"""Exercise the staged Pie AudioService branch against missing and present HDMI managers."""
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = """
class AudioBoot {
    static class PackageManager {
        static final int FEATURE_HDMI_CEC = 1;
        boolean hasSystemFeature(int unused) { return feature; }
    }
    static class HdmiControlManager {
        Object getTvClient() { return this; }
        Object getPlaybackClient() { return this; }
    }
    static class AudioSystem { static final int DEVICE_ALL_HDMI_SYSTEM_AUDIO_AND_SPEAKER = 1; }
    static boolean feature;
    HdmiControlManager manager, mHdmiManager;
    AudioBoot mContext = this;
    PackageManager getPackageManager() { return new PackageManager(); }
    HdmiControlManager getSystemService(Class<?> cls) { return manager; }
    Object mHdmiPlaybackClient, mHdmiTvClient;
    int mFixedVolumeDevices = 1;
    boolean mHdmiCecSink = true;
    boolean ready;
    void start() {
        BODY
        ready = true;
    }
    public static void main(String[] args) {
        for (int i = 0; i < 4; i++) {
            AudioBoot instance = new AudioBoot();
            feature = (i & 1) != 0;
            if ((i & 2) != 0) instance.manager = new HdmiControlManager();
            instance.start();
            if (!instance.ready || (instance.mHdmiPlaybackClient != null) != (i == 3)
                || (instance.mFixedVolumeDevices == 0) != (i == 3))
                throw new AssertionError(i);
        }
    }
}
"""


def check(path):
    text = path.read_text()
    begin = text.index("if (mContext.getPackageManager().hasSystemFeature(PackageManager.FEATURE_HDMI_CEC)) {")
    end = text.index("mNm = (NotificationManager)", begin)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "AudioBoot.java"
        path.write_text(SOURCE.replace("BODY", text[begin:end]))
        subprocess.run(["javac", "-d", folder, str(path)], check=True)
        subprocess.run(["java", "-cp", folder, "AudioBoot"], check=True)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
