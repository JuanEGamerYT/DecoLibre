# Archivo · Experimento con Android 16

[DecoLibre](../README.md) · Este prototipo genérico se conserva para comparar arquitecturas. La placa de referencia usa [Android 9](PIE.md).

El producto de laboratorio decolibre_tv_arm parte de [la base de TV de Android 16](https://android.googlesource.com/device/google/atv/+/android-16.0.0_r1/products/gsi_tv_base.mk) y usa la [placa genérica ARMv7-A con NEON](https://android.googlesource.com/platform/build/+/android-16.0.0_r1/target/board/generic/BoardConfig.mk). Compila la interfaz desde Java con Soong, selecciona DecoLibreTvHome en lugar de TvSampleLeanbackLauncher y añade nuestra animación en system/product/media. Hereda el teclado Leanback, TvSettings y TvProvision. No contiene aplicaciones de Google ni Netflix.

**Estado** · Se preparó el árbol del producto en ARM64 con archivos de referencia de la etiqueta android-16.0.0_r1. Se verificaron rutas, recursos y una expansión parcial de Make. Falta compilar system.img con Soong y probarlo. Esta etiqueta es una referencia para desarrollo, sin garantía de parches actuales.

## Alcance

La [GSI](https://source.android.com/docs/core/tests/vts/gsi) espera interfaces de proveedor compatibles con Treble. La [configuración de la GSI](https://android.googlesource.com/platform/build/+/android-16.0.0_r1/target/board/BoardConfigGsiCommon.mk) excluye el kernel. La R329Q_V8.1 observada usa Android 7.1.2, con /vendor enlazado a /system/vendor. El kernel 3.10.104 y los módulos antiguos no aportan esas interfaces. No grabes la GSI en el deco ni la combines con las imágenes de laboratorio. Falta portar el kernel y la capa de hardware, adaptar el arranque, validar la memoria de 1 GiB y el espacio disponible, y probar recuperación e instalación en eMMC.

## Preparar y compilar

Usá un árbol limpio en Linux x86-64 con [los requisitos de AOSP](https://source.android.com/docs/setup/start/requirements), Repo, Git y Python 3.10 o posterior. Desde la raíz de DecoLibre, en un directorio de destino nuevo con espacio para el código y las salidas, ejecutá lo siguiente.

```bash
AOSP="$HOME/aosp-decolibre-16"
mkdir "$AOSP" && (
  cd "$AOSP" &&
  repo init -u https://android.googlesource.com/platform/manifest -b android-16.0.0_r1 --partial-clone &&
  repo sync -c -j4
) && bash tools/build_aosp_tv.sh "$AOSP"
```

Para preparar solo las fuentes del producto, ejecutá python3 tools/aosp_tv.py "$AOSP" en cualquier arquitectura con el árbol descargado. El script crea device/decolibre/tv y rechaza cambios locales en los archivos que instalaría. Conservá tus ediciones en una rama independiente. No copies el repositorio completo a AOSP. El flujo antiguo de vendor/decolibre con APK precompilado es independiente.

La compilación selecciona decolibre_tv_arm, aosp_current y userdebug, comprueba ARM y API 36 y solicita systemimage. Los resultados van en out-decolibre-tv. Antes de declarar compatibilidad hay que verificar las aplicaciones incluidas, el inicio con el mando y la reproducción real en hardware compatible.

## Servicios de video en la unidad de fábrica

- YouTube para TV 2.05.03 se cierra con NullPointerException al consultar un mapa. La reproducción web funciona en la unidad probada. [YouTube limita el soporte según dispositivo y modelo](https://support.google.com/youtube/answer/7582560?hl=es-419).
- Netflix 8.98.0 es la edición móvil. Se observó Widevine L3 mediante MediaDrm. [Netflix indica calidad SD con L3 en móviles compatibles](https://help.netflix.com/es/node/23939). Esto no confirma reproducción en una TV box. Para la edición de TV, [Netflix exige un dispositivo compatible](https://help.netflix.com/es/node/100226).
- [La certificación de Play Protect](https://support.google.com/android/answer/7165974?hl=es) es independiente del nivel de Widevine. Registrar por separado si cada app se ofrece en la tienda, abre, admite inicio de sesión y reproduce imagen y sonido. No compartir credenciales, capturas de cuentas ni identificadores DRM.
