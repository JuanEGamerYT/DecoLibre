# Snapshot V0.1 · R329Q_V8.1

[Volver al proyecto](../../../../README.md) · Archivo del primer ensayo. Para comparar el inicio por software, consultá [Candy V0.2](../candy/README.md).

Prueba de Android 9 ARM de 32 bits desde microSD para RK3228A. El kernel 4.4 se conserva. Las particiones internas deben seguir deshabilitadas. Este directorio contiene componentes de desarrollo. No distribuye la imagen privada, APK de terceros, claves ni bibliotecas del fabricante.

## Inicio

1. U-Boot pasa `rdinit=/splash` al kernel. El programa estático `splash.c` usa un `logo.h` generado localmente con un arreglo `rgb` de 640 × 220 × 3 bytes RGB, por filas. Comprueba el framebuffer de 32 bits, intenta mostrar una sola imagen y ejecuta el init original incluso si no hay video.
2. Android prepara los paquetes y abre HOME. El logo puede desaparecer cuando SurfaceFlinger toma la pantalla. La cabecera interactiva depende de que el sistema lance la actividad.
3. Home consulta las apps e íconos en un hilo separado del que lee los programas publicados por YouTube TV y Netflix. El orden de las filas usa las aperturas desde DecoLibre. Sin programas visibles se omite la fila. Para mover una app, mantené OK, usá izquierda o derecha y confirmá con OK. Atrás cancela.

El APK normal solo solicita lectura de la guía. En la imagen privada de Pie el inicio se instala como app privilegiada y necesita que la plataforma autorice la lectura de programas de otros paquetes. La disponibilidad de recomendaciones depende también de cada app.

## Mando

Con Python 3 y las utilidades de device-tree-compiler, ejecutá en este directorio lo siguiente. El tercer archivo debe ser nuevo.

```sh
python3 remote.py original.dtb base-pie-sd.dtb prueba.dtb
```

La base es específica de la prueba HDMI de esta placa. El script comprueba recursos del PWM, copia nueve tablas con 236 pares de códigos, desactiva el receptor GPIO alternativo y deja desactivado el despertar por PSCI. No escribe en la tarjeta. Probá flechas, OK, Atrás y pulsación larga con un teclado USB disponible para comparar.

## GPU y verificación física

La variante de referencia usa SwiftShader. La experimental combina EGL de Mali-400 para Pie, gralloc e ION del equipo y una biblioteca auxiliar ARM con las dos funciones de DRM que importa EGL. Compilá prime.c para Bionic ARM de 32 bits como libdpr.so. Esa biblioteca solo sirve para este consumidor. Conservá las bibliotecas generales de Android. Verificá dependencias y símbolos con tools/audit_system.py antes de probar el arranque.

Con depuración habilitada por el propietario y una sesión ADB autorizada, comprobá en el dispositivo lo siguiente.

```sh
adb shell getprop sys.boot_completed
adb shell dumpsys SurfaceFlinger | grep -i GLES
adb shell dumpsys gfxinfo org.decolibre.home framestats
adb shell dumpsys input
```

La propiedad ro.hardware.egl expresa una selección. Para confirmar aceleración hace falta observar el renderizador real y probar navegación, reproducción y estabilidad. Si falla, apagá y retirá la tarjeta para volver al sistema interno. Esta prueba no certifica Android, Google Play ni reproducción con DRM. Evitá usar cuentas personales en imágenes de laboratorio con claves de desarrollo.

## Bienvenida de DecoLibre

Al abrir el inicio por primera vez, el asistente ofrece red, nombre visible local y una cuenta de Google opcional. Se puede omitir. El nombre pertenece a la interfaz y no crea otro usuario del sistema. Para la red y la cuenta se abren los ajustes nativos del dispositivo. El inicio no solicita contraseñas. En esta imagen de laboratorio usá una cuenta de prueba. TvProvision de AOSP sigue marcando el sistema como configurado antes de abrir HOME.

El perfil de fábrica usa gris carbón `#101012`. Si Play Store publica programas de apps con enlaces de detalles en el proveedor de TV, se muestran al final. En ausencia de esos programas se ofrece abrir la tienda, siempre que esté instalada. Iniciar sesión por sí solo no garantiza que aparezcan recomendaciones.

## Vista previa de TV

La composición usa como referencia [Diseño para TV](https://developer.android.com/design/ui/tv?hl=es-419) y [pestañas de Material para TV](https://developer.android.com/design/ui/tv/guides/components/tabs?hl=es-419). El mando cambia la vista previa al enfocar una app o programa. Usa el banner de la actividad, el de la aplicación o su ícono, según disponibilidad. No reproduce videos automáticamente. El botón junto al logo usa el recurso del autenticador com.google de Play Services. Sin él aparece un perfil genérico. No lee cuentas ni fotos personales.
