# Consultar la versión del Android instalado

[DecoLibre](../README.md) · Herramienta opcional para contrastar los datos del menú de fábrica.

Aplicación independiente para consultar el modelo, la compilación, la API, el kernel y el parche informado. Se abre desde Apps y se cierra con Atrás. No pide permisos ni modifica Ajustes.

La API 25 corresponde a Android 7.1. Se muestra 7.1.2 únicamente si la huella de la compilación contiene esa versión y coincide el identificador de compilación. En los demás casos se muestra la API. Son indicios locales y el fabricante podría alterar todos esos campos.

Para construir un APK de desarrollo con JDK 17, zip, ANDROID_HOME, Android SDK Platform 28 y Build Tools 35.0.0, ejecutá en la raíz del repositorio

```bash
bash tools/build_info.sh
adb -s "$DECO" install -r build/Info-debug.apk
```

Usá el identificador autorizado de adb devices en DECO. Cada entorno genera su propia firma de desarrollo. Una actualización requiere la misma clave que el APK instalado.
