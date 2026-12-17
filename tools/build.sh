#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/check.py
sdk=${ANDROID_HOME:?Definí ANDROID_HOME}
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir -p build "$out/classes" "$out/assets/profiles"
cp profiles/*.json "$out/assets/profiles/"
"$bt/aapt2" compile --dir android/res -o "$out/resources.zip"
"$bt/aapt2" link -o "$out/base.apk" -I "$jar" --manifest android/AndroidManifest.xml -A "$out/assets" --java "$out/gen" "$out/resources.zip"
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$out/classes" android/src/*.java "$out/gen/org/decolibre/home/R.java"
"$bt/d8" --min-api 21 --lib "$jar" --output "$out" "$out"/classes/org/decolibre/home/*.class
(cd "$out" && zip -q base.apk classes.dex)
"$bt/zipalign" -f 4 "$out/base.apk" "$out/aligned.apk"
key="${DECO_DEBUG_KEY:-$HOME/.android/decolibre-debug.jks}"
if [[ ! -f "$key" ]]; then
    mkdir -p "$(dirname "$key")"
    (umask 077; keytool -genkeypair -keystore "$key" -alias decolibre -keyalg RSA -keysize 2048 -validity 3650 -storepass android -keypass android -dname CN=DecoLibreDebug)
fi
"$bt/apksigner" sign --ks "$key" --ks-pass pass:android --out build/DecoLibre-debug.apk "$out/aligned.apk"
"$bt/apksigner" verify --verbose build/DecoLibre-debug.apk
