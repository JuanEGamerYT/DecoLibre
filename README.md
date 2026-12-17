# DecoLibre

Un sistema Android para decos con una base fija para cada placa y un menú que cualquiera pueda personalizar con IA. El primer objetivo es una **microSD de arranque para R329Q_V8.1 con RK3228A**. Kanji simple es el diseño inicial, sin logotipo.

**Estado experimental · Todavía no hay una imagen .img de Android TV para grabar.** Lo disponible hoy es la interfaz compilable y una ficha de placa. El APK se abre dentro de Android. No contiene el sistema operativo.

| Componente | Estado |
|---|---|
| Menú Android con control remoto | Compilación de pruebas, pendiente de prueba en el deco |
| Kanji simple y TV panorámica | Perfiles JSON incluidos |
| Integración en AOSP | Archivos de producto preparados, sin compilación completa |
| Arranque desde microSD sin escribir en eMMC | Pendiente de validar en la placa física |

## Personalizar

[Copiá el prompt para tu IA](docs/INTERFAZ.md) y adjuntá [Kanji simple](profiles/kanji.json) o [TV panorámica](profiles/tv.json). El archivo controla colores, título, columnas y accesos. La IA no necesita acceso al televisor, a GitHub ni al sistema operativo.

## Probar la interfaz en Android existente

En [Actions](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/check.yml) elegí una compilación exitosa de main y descargá DecoLibre-debug desde los artefactos. Extraé el ZIP e instalá el APK solo en un dispositivo de pruebas. La app funciona desde Android 5 (API 21 como mínimo declarado). Las firmas de prueba cambian entre ejecuciones de CI, por lo que puede ser necesario desinstalar la anterior y volver a importar el perfil.

Abrí DecoLibre como aplicación, sin elegirla como inicio permanente. Si Android ofrece elegir un inicio, usá **Solo una vez**. Podés desinstalarla desde Ajustes → Aplicaciones. No desactives el inicio de fábrica. Las aplicaciones de streaming no se incluyen y su compatibilidad depende del equipo y el proveedor.

## Desarrollo

En Linux x86-64 con Python 3, JDK 17, zip, Android SDK 35 y Build Tools 35.0.0 disponibles en ANDROID_HOME:

```sh
python3 tools/check.py
python3 -m unittest discover -s tests
bash tools/build.sh
```

La salida es `build/DecoLibre-debug.apk`. El proceso crea una clave local de depuración y verifica la firma. No uses esa clave para producción.

Para integrar el menú en una compilación de desarrollo AOSP basada en Make, ubicá este repositorio en `vendor/decolibre`, compilá el APK y añadí al producto de TV la línea `$(call inherit-product, vendor/decolibre/system/product.mk)`. El módulo precompilado se llama DecoLibreHome. Se conserva la selección de inicio manual. Esto presupone que ya existe un árbol de Android funcional para la placa. No convierte por sí solo un Android de tablet en Android TV.

## Colaborar con otra placa

Consultá la [ficha de hardware y los requisitos de arranque](boards/r329q-v8.1/README.md) y [cómo colaborar](CONTRIBUTING.md). Los paquetes de controladores, kernel, cargador y árbol de dispositivos pertenecen a cada placa. La interfaz es común.

Proyecto independiente bajo Apache 2.0. Las marcas pertenecen a sus titulares. No incluye servicios propietarios de Google, claves DRM ni firmware del fabricante. La personalización no otorga [certificación de Google](https://source.android.com/docs/compatibility/compatibility-faq).
