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
# Synthetic Main10 stream for metadata checks, not a calibrated luminance chart.
hdr="$tmp/assets/hdr10.mp4"
ffmpeg -nostdin -loglevel error -f lavfi -i testsrc2=size=1280x720:rate=12 \
    -frames:v 12 -threads 1 -an -pix_fmt yuv420p10le -c:v libx265 -preset ultrafast \
    -tag:v hvc1 -color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc \
    -x265-params 'pools=none:frame-threads=1:log-level=error:hdr10=1:colorprim=9:transfer=16:colormatrix=9:repeat-headers=1:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1):max-cll=1000,400' "$tmp/main10.mp4"
# Carry VUI colorimetry into the MP4 colr/nclx box for Pie's MediaExtractor.
ffmpeg -nostdin -loglevel error -i "$tmp/main10.mp4" -map 0:v:0 -c copy -movflags +write_colr -tag:v hvc1 "$hdr"
grep -aFq colrnclx "$hdr"
ffprobe -loglevel error -select_streams v:0 -show_streams -show_frames -of json "$hdr" |
    python3 -c 'import json,sys
probe=json.load(sys.stdin)
s=probe["streams"][0]
types={d["side_data_type"] for d in probe["frames"][0]["side_data_list"]}
if not (len(probe["frames"]) == 12 and s["profile"] == "Main 10" and
        s["pix_fmt"] == "yuv420p10le" and s["color_primaries"] == "bt2020" and
        s["color_transfer"] == "smpte2084" and s["color_space"] == "bt2020nc" and
        {"Mastering display metadata", "Content light level metadata"} <= types):
    sys.exit("Muestra HDR10 inválida")'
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
