#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
sdk=${ANDROID_HOME:?Definí ANDROID_HOME}
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-28/android.jar"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir -p build "$out/classes" "$out/res/drawable-nodpi"
cp android/res/drawable-nodpi/deco_icon.png android/res/drawable-xhdpi/deco_banner.png "$out/res/drawable-nodpi/"
"$bt/aapt2" compile --dir "$out/res" -o "$out/res.zip"
"$bt/aapt2" link -o "$out/base.apk" -I "$jar" --manifest info/AndroidManifest.xml "$out/res.zip"
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$out/classes" info/Info.java
"$bt/d8" --min-api 23 --lib "$jar" --output "$out" "$out"/classes/org/decolibre/info/*.class
(cd "$out" && zip -q base.apk classes.dex)
"$bt/zipalign" -f 4 "$out/base.apk" "$out/aligned.apk"
key="$HOME/.android/decolibre-info-debug.jks"
if [[ ! -f "$key" ]]; then
    mkdir -p "$(dirname "$key")"
    keytool -genkeypair -keystore "$key" -alias info -keyalg RSA -keysize 2048 -validity 3650 -storepass android -keypass android -dname CN=DecoLibreInfoDebug
fi
"$bt/apksigner" sign --ks "$key" --ks-pass pass:android --out build/Info-debug.apk "$out/aligned.apk"
"$bt/apksigner" verify --verbose build/Info-debug.apk
