#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fetch() {
    mkdir -p "$work/$(dirname "$3")"
    curl -fsSL --retry 3 "https://android.googlesource.com/$1/+/android-9.0.0_r61/$2?format=TEXT" | base64 -d > "$work/$3"
}
fetch device/google/atv products/atv_base.mk device/google/atv/products/atv_base.mk
for f in board/generic_arm_a/BoardConfig.mk board/treble_common.mk product/go_defaults_common.mk; do
    fetch platform/build target/$f build/make/target/$f
done
python3 tools/pie.py "$work"
src="$work/device/decolibre/pie"
out="$PWD/build/pie-dist"
mkdir -p "$work/classes" "$out"
bt="$ANDROID_HOME/build-tools/35.0.0"
jar="$ANDROID_HOME/platforms/android-28/android.jar"
"$bt/aapt2" compile --dir "$src/res" -o "$work/res.zip"
"$bt/aapt2" link -o "$work/base.apk" -I "$jar" --manifest "$src/AndroidManifest.xml" -A "$src/assets" --java "$work/gen" "$work/res.zip"
javac -source 8 -target 8 -encoding UTF-8 -bootclasspath "$jar" -d "$work/classes" "$src"/src/*.java "$work"/gen/org/decolibre/home/R.java
"$bt/d8" --min-api 21 --lib "$jar" --output "$work" "$work"/classes/org/decolibre/home/*.class
(cd "$work" && zip -q base.apk classes.dex)
"$bt/zipalign" -f 4 "$work/base.apk" "$work/aligned.apk"
keytool -genkeypair -keystore "$work/debug.jks" -alias lab -keyalg RSA -keysize 2048 -validity 365 -storepass android -keypass android -dname CN=DecoLibre9Lab
"$bt/apksigner" sign --ks "$work/debug.jks" --ks-pass pass:android --out "$out/DecoLibre9Home-lab.apk" "$work/aligned.apk"
"$bt/apksigner" verify --verbose "$out/DecoLibre9Home-lab.apk"
tar -C "$work" -czf "$out/DecoLibre9-producto.tar.gz" device/decolibre/pie
cp LICENSE tools/build_pie.sh tools/pie.py "$out/"
cd "$out"
git rev-parse HEAD > commit.txt
echo 'Fuentes del producto Android 9 y APK de prueba API 28. El script de compilación requiere el repositorio completo. Sin system.img ni instalador. No grabar.' > LEEME.txt
sha256sum * > "$work/sums"
mv "$work/sums" SHA256SUMS
sha256sum -c SHA256SUMS
