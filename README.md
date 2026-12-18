![DecoLibre](brand/header.png)

# DecoLibre

**Objetivo** · Instalar Android para TV en la memoria interna de un decodificador usando una microSD de instalación. Una vez instalado, el deco debe arrancar sin tarjeta y permitir cambiar el menú sin reinstalar Android.

**Estado experimental** · Todavía no hay una imagen instalable ni una versión certificada por Google. GitHub Actions ya generó [system.img de Android 9](docs/PIE-CLOUD.md) y también permite compilar por separado aplicaciones y kernels de laboratorio. No los grabes en una microSD. [Aplicaciones de TV y Wi-Fi](docs/APPS-TV.md) · [Prueba de arranque ARM y diseño de la tarjeta](docs/PRUEBA-SD.md) · [Seguimiento del instalador](https://github.com/JuanEGamerYT/DecoLibre/issues/1).

[**DecoLibre 9 · Android 9 y Linux 4.4**](docs/PIE.md) · Objetivo principal para la R329Q_V8.1 con 1 GiB de RAM, ARM de 32 bits y variante user sin root añadido. [Compilar system.img](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/pie-cloud.yml) · [Compilar el kernel y el inicio](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/decolibre9.yml).

[Evaluar un system.img y sus dependencias](docs/AUDITORIA-PIE.md) · [Consultar la versión de Android en el televisor](info/README.md)

[Experimento anterior de TV genérica con AOSP 16](docs/AOSP_TV.md).

[Compilar en GitHub Actions y comparar Android 9, 11 y 16](docs/ACCIONES.md) · Descargá el APK, el kernel de laboratorio y las fuentes del producto.

## Inicio DecoLibre

La app abre con el perfil DecoLibre y una pantalla de presentación. Usá las flechas y OK para navegar por filas. La barra superior permite buscar en YouTube, abrir la lista de apps, cambiar la interfaz o entrar en los ajustes de Android.

- **Explorar en YouTube** muestra novedades públicas de los canales elegidos en **Interfaz → Canales de YouTube**. Las portadas ilustradas abren búsquedas por tema. Las tarjetas con nombre del canal abren un video. Si Chrome está disponible, DecoLibre lo usa para estos enlaces. El ícono de YouTube abre la app instalada.
- **Tus apps** pone primero los accesos instalados del perfil y completa la fila con aplicaciones del dispositivo. El menú Apps también muestra las aplicaciones de TV.
- **Accesos rápidos** abre funciones locales. **Volver a abrir** recuerda hasta seis aplicaciones lanzadas desde la fila o el menú Apps. Para limpiar esa lista usá **Interfaz → Borrar apps recientes**. No mide el progreso de películas o series.

La app consulta los feeds públicos de youtube.com y descarga miniaturas de i.ytimg.com por HTTPS al abrir y cada 30 minutos en primer plano. Esas solicitudes comunican a Google la IP de la conexión y los identificadores solicitados. No se solicitan credenciales ni se lee el historial de cuentas. Para desactivar las consultas de canales, desmarcá todos y guardá. Los resultados se conservan en memoria. Si no hay novedades disponibles al iniciar, quedan las búsquedas ilustradas.

El [logo vectorial](brand/decolibre.svg) y la [animación para AOSP](system/media/bootanimation.zip) son recursos del proyecto. El APK no modifica la animación de encendido de fábrica. El ZIP de animación no es firmware ni se instala desde recovery.

## Para qué placa se diseñó

[Laboratorio de kernel y controladores de la R329Q_V8.1](boards/r329q-v8.1/LAB.md)

La referencia es la **placa R329Q_V8.1 del 15 de junio de 2020** con los componentes de la tabla. El equipo examinado se vende como Kanji Smarter 4K Plus (KJ-SMART4KPLUS). Un deco de otra marca puede compartir la placa y dos unidades de la misma marca pueden tener componentes distintos. Verificá la revisión impresa, las memorias y el WiFi antes de evaluar una imagen.

| Componente | Unidad de referencia |
|---|---|
| SoC | Rockchip RK3228A según el encapsulado. El árbol del kernel anuncia rockchip,rk3229 |
| RAM | 4 × Hynix H5TQ2G43BFR, 1 GiB DDR3 nominal |
| Almacenamiento | SK hynix H26M41204HPR, 8 GB eMMC nominales |
| WiFi | SV6256P por SDIO, módulo ssv6x5x |
| Mando | Infrarrojo PWM 110b0030, nueve perfiles en el árbol de dispositivos |
| Gráficos, video y audio | Mali, Rockchip OMX/MPP, audio y HDMI-CEC rk30board |
| Android de fábrica observado | Base 7.1.2, API 25, ARM de 32 bits, kernel 3.10.104. La interfaz muestra 10.1 |

[Detalles de la placa](boards/r329q-v8.1/README.md) · [Referencia SHA-256](boards/r329q-v8.1/reference.json) · [Cómo colaborar](CONTRIBUTING.md)

## Qué podés hacer hoy

- **Comparar otro deco.** El primer prompt guía una extracción local por ADB y compara los archivos y el mapa de particiones con los del Kanji. También sirve para otra unidad del mismo modelo.
- **Cambiar solo la interfaz.** El segundo prompt genera un perfil JSON para DecoLibre. La app incluye [DecoLibre](profiles/decolibre.json), [Kanji simple](profiles/kanji.json) y [TV panorámica](profiles/tv.json). No hace falta reinstalar Android.
- **Trabajar en la imagen.** Falta una base de Android TV compatible y redistribuible para esta revisión, el arranque del instalador y una prueba física de recuperación. [Plan de integración](boards/r329q-v8.1/README.md#qué-falta-para-la-imagen).

## Cómo funciona el detector

1. El deco sigue usando su Android actual. Desde una computadora de la misma red, con autorización en pantalla, corrés [tools/deco.py](tools/deco.py) por ADB. No hace falta una tarjeta.
2. El programa copia al equipo local una selección de archivos legibles y calcula la huella SHA-256 de cada uno. También lee propiedades del sistema y el mapa de particiones. La referencia incluye 60 archivos y 14 particiones de la unidad examinada.
3. Compará los resultados en `local/deco-*/differences.json`. Un objeto vacío indica coincidencia de los datos observados. Si hay diferencias, revisá los campos o archivos marcados antes de elegir una base. Una revisión física distinta podría usar exactamente los mismos archivos.
4. La detección no compila, adapta ni instala una ROM. No hay detección automática desde la microSD. Un futuro instalador necesitará comprobar por sí mismo la placa y el destino antes de escribir en la eMMC.

Las **fuentes** son el código y las configuraciones que permiten reconstruir el kernel, los módulos y el sistema. Un archivo compilado como `ssv6x5x.ko` puede servir para identificar la versión original, pero no aporta el código para recompilarlo. Una [imagen genérica de Android](https://source.android.com/docs/core/tests/vts/gsi) presupone interfaces de hardware compatibles. No hay evidencia de soporte Treble en la unidad de referencia.

## Antes de usar ADB

En el televisor, buscá la dirección IP en Ajustes → Red o consultá los dispositivos conectados al router. Usá únicamente un equipo propio o autorizado en una red de confianza. Anotá también el puerto que muestre Android. El Kanji de referencia ya escuchaba en 5555 con depuración USB habilitada. En otros modelos puede hacer falta [emparejamiento inalámbrico](https://developer.android.com/tools/adb) y el puerto de conexión puede ser distinto. No publiques ADB en Internet.

Necesitás Python 3.9 o superior, ADB y una copia local de este repositorio. Ejecutá los comandos desde la raíz. Sustituí IP y PUERTO por tus valores. Si tu IA no puede ejecutar comandos en tu computadora, pedile los pasos para ejecutarlos vos. No le envíes claves privadas o copias de memoria interna.

## Prompt 1 · Identificar la placa y preparar una adaptación

Copiá este bloque y completá la primera línea. La etapa de inventario solo lee el deco.

```text
Tengo autorización para trabajar en el deco IP:PUERTO. Placa y componentes conocidos: ______.
Usá el repositorio JuanEGamerYT/DecoLibre. El objetivo es instalar Android TV
en la eMMC mediante una microSD temporal y arrancar después sin tarjeta.

1. Comprobá adb version y la IP que te di. Si falta, ayudame a encontrarla en
   Ajustes de red o en mi router. No pruebes otros equipos. Si Android muestra
   emparejamiento, guiame con adb pair IP:PUERTO_DE_EMPAREJAMIENTO y dejá que
   ingrese el código localmente. Usá después el puerto de conexión.
2. Ejecutá adb connect IP:PUERTO y adb devices -l. Si aparece unauthorized,
   esperá a que verifique la huella y acepte en la TV. Confirmá el modelo con
   adb -s IP:PUERTO shell getprop ro.product.model. Detenete si no es el mío.
3. Corré python3 tools/deco.py IP:PUERTO. Conservá en local/ los archivos
   accesibles del equipo. Revisá inventory.json y differences.json. Incluí
   audio, HDMI-CEC, gráficos, video, WiFi, módulos, mando y tablas infrarrojas.
   Señalá todo lo que no se pudo leer o no está contemplado por la herramienta.
   No uses root, no leas datos personales y no publiques binarios propietarios.
4. Compará con boards/r329q-v8.1/reference.json y board.json. Verificá por
   separado la revisión impresa, RAM, SoC, WiFi, almacenamiento, kernel, ABI,
   firmware, posiciones y tamaños de las particiones y método de recuperación.
5. Si coincide, buscá en Releases una imagen verificada para esa revisión.
   Comprobá procedencia, licencia, firma, SHA-256 y pruebas de arranque sin SD.
   Si falta la imagen, informalo. No confundas un APK con una imagen instalable.
6. Si hay diferencias, creá una ficha nueva en boards/ para mi revisión y una
   rama de adaptación sin sobrescribir la referencia. Prepará una tabla por
   componente con origen, hash, compatibilidad, licencia y prueba pendiente.
   Si existe una base compatible y autorizada, adaptá en el árbol de fuentes
   la configuración de placa, kernel, módulos, HAL, firmware WiFi y mando.
   Recompilá lo necesario. Si falta una dependencia, indicá cuál y detené esa
   etapa. Nunca copies módulos entre kernels suponiendo que funcionarán.
7. Entregá el diagnóstico, diferencias, resultados de pruebas y próximos pasos.
   Separá la certificación verificada de la simple compatibilidad técnica.
   No modifiques la identidad ni las protecciones. No flashees el dispositivo.
   Para una instalación futura pedime autorización específica después de
   verificar imagen, copia restaurable y recuperación en caso de fallo.
8. Cerrá la conexión que abriste con adb disconnect IP:PUERTO.
```

La herramienta busca una lista acotada de archivos en system y vendor y las tablas IR del nodo conocido. En otras placas puede faltar cobertura, incluso para controladores integrados en el kernel. Un archivo presente puede estar inactivo. No extrae el cargador, el kernel completo, claves, datos de cuentas ni una copia restaurable.

Cada lectura crea una carpeta privada en `local/`, excluida de Git. No la compartas. El código de salida 0 indica coincidencia de lo observado, 2 indica diferencias o lecturas incompletas y 1 indica un error de ejecución. La comparación es contra el Android de fábrica de referencia. Una actualización legítima también puede producir diferencias.

## Prompt 2 · Personalizar por IA sin reinstalar el sistema

Ejemplo para conservar un menú Kanji sencillo. El selector de documentos del televisor permite confirmar el cambio. [Alternativa sin ADB](docs/INTERFAZ.md).

```text
Mi deco autorizado está en IP:PUERTO. Quiero cambiar únicamente el menú de
DecoLibre. Preferencias: estilo Kanji sencillo, sin logo, tres columnas, fondo
azul oscuro, foco de alto contraste y YouTube primero. Otros cambios: ______.

1. Leé AGENTS.md y docs/INTERFAZ.md. Conectate solo a mi equipo con
   adb connect IP:PUERTO. Verificá la autorización, el modelo y que ya exista
   adb -s IP:PUERTO shell pm path org.decolibre.home. Si no está instalado,
   entregame el JSON y explicame qué falta sin instalar ni reemplazar nada.
2. Usá profiles/kanji.json o profiles/tv.json como plantilla. Confirmá solo
   los paquetes de los accesos que te pedí mediante pm path. No recopiles
   el listado completo de apps. Conservá una copia de mi perfil si te lo di.
3. Guardá el nuevo diseño en mi-tv.json sin sobrescribir mis archivos. Cambiá
   solo el título, nombre, colores, columnas y accesos dentro del esquema 1.
   Ejecutá python3 tools/check.py mi-tv.json y corregí cualquier error.
4. Si DecoLibre está instalado, ejecutá
   python3 tools/deco.py IP:PUERTO --perfil mi-tv.json
   Indicame el nombre verificado en Descargas. Guiame para elegir Interfaz →
   Importar JSON desde archivo → Descargas y confirmar en el televisor.
5. Comprobá conmigo que pueda navegar con flechas y OK. Para volver, elegí
   Interfaz → Kanji simple o reimportá el archivo anterior. No cambies el
   firmware, los permisos, el launcher predeterminado ni los servicios de Google.
   Cerrá tu conexión con adb disconnect IP:PUERTO.
```

## Qué podemos aprender de LineageOS

| Concepto | Alcance |
|---|---|
| [Firma del proyecto](https://github.com/LineageOS/lineage_wiki/blob/main/pages/signing_builds.md) | Permite verificar el origen de una compilación con una clave conocida. Una versión oficial de un proyecto comunitario puede llevar su propia firma. |
| [Aplicaciones de Google](https://github.com/LineageOS/lineage_wiki/blob/main/pages/gapps.md) | LineageOS las ofrece como opción de instalación separada, también para TV. Instalar Play Store no concede certificación. |
| [Registro de una ROM personalizada](https://www.google.com/android/uncertified/warningauto) | Google contempla el registro de una unidad para usar sus aplicaciones. Esto no certifica la ROM para distribución. |
| [Play Integrity](https://github.com/LineageOS/lineage_wiki/blob/main/pages/quirks/snet.md) | Las aplicaciones pueden exigir comprobaciones que fallen con una ROM comunitaria. LineageOS no altera las respuestas. |
| [Compatibilidad de Netflix](https://help.netflix.com/es/node/57688) | El proveedor tiene requisitos propios. La reproducción debe comprobarse aparte. |

Para cada versión de DecoLibre conviene publicar los resultados por separado. Arrancar sin tarjeta, reproducir video, tener Play Store y mostrar certificación de Play Protect son pruebas diferentes.

## Certificación y aplicaciones

[Google explica los requisitos de compatibilidad y licencia](https://source.android.com/docs/compatibility/compatibility-faq). AOSP permite construir un sistema, pero instalarlo, copiar controladores o pasar pruebas no concede una licencia de Google Play. Una modificación del firmware puede afectar la certificación existente. Un perfil JSON cambia solo la app y no acredita el estado del equipo.

Verificá **Play Store → Ajustes → Información → Certificación de Play Protect**. La unidad de referencia mostró «Dispositivo no certificado». Si necesitás certificación, consultá al [fabricante](https://kanji.com.ar/servicio-tecnico/) por una versión oficial para la revisión exacta. [Ayuda de Google](https://support.google.com/googleplay/answer/7165974?hl=es). La disponibilidad de Netflix y su calidad de reproducción dependen también del proveedor.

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

## Participar

Consultá la [ficha de hardware y los requisitos de arranque](boards/r329q-v8.1/README.md) y [cómo colaborar](CONTRIBUTING.md). Los paquetes de controladores, kernel, cargador y árbol de dispositivos pertenecen a cada placa. La interfaz es común.

Proyecto independiente bajo Apache 2.0. Las marcas pertenecen a sus titulares. No incluye servicios propietarios de Google, claves DRM ni firmware del fabricante. La personalización no otorga [certificación de Google](https://source.android.com/docs/compatibility/compatibility-faq).
