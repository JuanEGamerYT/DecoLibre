#!/usr/bin/env bash
# Run from the repo root with Android build-tools on PATH.
set -euo pipefail
umask 077
jar=${ANDROID_JAR:-${ANDROID_HOME:?}/platforms/android-28/android.jar}
test -f "$jar"
mkdir -p local
tmp=$(mktemp -d local/media.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/assets" "$tmp/classes"
for name in avc hevc vp9; do
    case "$name" in
        avc) opts=(-c:v libx264 -preset ultrafast -profile:v baseline); ext=mp4 ;;
        hevc) opts=(-c:v libx265 -preset ultrafast -x265-params pools=none:frame-threads=1:log-level=error -tag:v hvc1); ext=mp4 ;;
        vp9) opts=(-c:v libvpx-vp9 -deadline realtime -cpu-used 8); ext=webm ;;
    esac
    clip="$tmp/assets/$name.$ext"
    ffmpeg -nostdin -loglevel error -f lavfi -i testsrc2=size=1280x720:rate=12 \
        -frames:v 12 -threads 1 -an -pix_fmt yuv420p "${opts[@]}" "$clip"
    test "$(ffprobe -loglevel error -count_frames -select_streams v:0 \
      -show_entries stream=nb_read_frames -of csv=p=0 "$clip")" = 12
done
aapt2 link -o "$tmp/base.apk" -I "$jar" --manifest media-lab/AndroidManifest.xml \
    -A "$tmp/assets" -0 mp4 -0 webm
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$tmp/classes" media-lab/src/*.java
d8 --min-api 28 --lib "$jar" --output "$tmp" "$tmp"/classes/org/decolibre/medialab/*.class
zip -qj "$tmp/base.apk" "$tmp/classes.dex"
zipalign -f 4 "$tmp/base.apk" "$tmp/aligned.apk"
ks=local/medialab-debug.jks
if [[ ! -e "$ks" ]]; then
    keytool -genkeypair -keystore "$ks" -alias lab -keyalg RSA -keysize 2048 \
        -validity 3650 -storepass android -keypass android -dname CN=MediaLabDebug
fi
apksigner sign --ks "$ks" --ks-pass pass:android --out "$tmp/probe.apk" "$tmp/aligned.apk"
apksigner verify "$tmp/probe.apk"
mv "$tmp/probe.apk" local/MediaLab.apk
