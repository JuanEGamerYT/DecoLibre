![DecoLibre](brand/header.png)

# DecoLibre

Un sistema de televisión basado en **Android 9 AOSP y Linux 4.4** para recuperar decodificadores con pocos recursos. La pantalla de inicio se maneja con el control remoto y se puede personalizar sin reinstalar Android.

**[🟡 Aurora V0.3 · Descargar la preview](https://github.com/JuanEGamerYT/DecoLibre/releases/tag/v0.3-aurora-preview)** &nbsp; · &nbsp; [Versiones y descargas](https://github.com/JuanEGamerYT/DecoLibre/releases) &nbsp; · &nbsp; [Guía de microSD](docs/MICROSD.md) &nbsp; · &nbsp; [Personalizar con IA](docs/INTERFAZ.md)

## ¿En qué equipo se prueba?

La primera placa es la **R329Q_V8.1** de un Kanji Smarter 4K Plus. Tiene un Rockchip RK3228A de cuatro núcleos, GPU Mali‑400, 1 GiB de RAM, eMMC de 8 GB y Wi‑Fi SV6256P. Antes de elegir una imagen, comprobá la [revisión y los componentes](boards/r329q-v8.1/README.md). Dos cajas con el mismo nombre comercial pueden llevar placas distintas.

## Qué estamos probando

- **Inicio y memoria.** Primero aparecen las apps. Después se cargan el avatar y las recomendaciones disponibles. Aurora permite elegir cuánta memoria comprimir con zRAM.
- **Imagen y sonido.** Estamos probando la aceleración Mali, los códecs, HDMI‑CEC y los cambios de resolución con vuelta automática si no confirmás en 15 segundos.
- **Uso diario.** Para la V1 estable queremos verificar arranque, fluidez, reproducción, mando, Wi‑Fi y recuperación en la placa real. Después ampliaremos el soporte por revisión. La instalación interna y el uso de microSD para apps quedan para V3.

## Qué incluye la edición pública

| Componente | Disponibilidad |
| --- | --- |
| Inicio DecoLibre, perfiles DecoLibre, Kanji simple y TV | Incluidos |
| Ajustes de TV y teclado de Android | Incluidos en Aurora |
| Google Play Store y Servicios de Google | No incluidos |
| Netflix, YouTube, Spotify, Prime Video, HBO Max, Pluto TV y navegador TV Bro | No incluidos. Se prueban por separado en el laboratorio |
| Certificación de Google y Widevine | Sin certificación de Google ni proveedor Widevine integrado |

Las muestras locales de H.264, HEVC y VP9 mostraron imagen en el emulador. Sigue pendiente confirmar la reproducción de Netflix y YouTube en el Kanji. [Pruebas y limitaciones](docs/APPS-TV.md)

## Cómo probarlo

**Si ya tenés Android**, podés [probar solo la interfaz](docs/INTERFAZ.md) y volver a tu menú habitual. Con un perfil JSON podés cambiar el fondo, los colores y el orden de las apps.

### Probar Aurora V0.3 desde microSD

La preview llegó al asistente de configuración en QEMU con 1 GiB de RAM y 256 MiB de zRAM. Falta probar esta imagen en la placa física. El asistente conserva un rótulo de Candy. El servicio HDMI‑CEC reintenta arrancar cuando falta el dispositivo. Usá Ethernet y teclado USB. La edición pública usa gráficos por software.

1. Descargá el [paquete de Aurora](https://github.com/JuanEGamerYT/DecoLibre/releases/tag/v0.3-aurora-preview) y verificá su suma SHA‑256. El ZIP contiene un generador para Windows, Linux y macOS.
2. Seguí la [guía para crear la imagen](https://github.com/JuanEGamerYT/DecoLibre/tree/v0.3-aurora-preview/aurora/sd) con Python y el XZ original de Multitool para RK322x. El programa combina los componentes en tu computadora y verifica el resultado.
3. Grabá **solo la imagen final .img** en una microSD vacía de 8 GB o más con [Rufus](https://rufus.ie/es/), [Raspberry Pi Imager](https://www.raspberrypi.com/software/) o [balenaEtcher](https://etcher.io/). La herramienta borra la tarjeta y crea las particiones. [Instrucciones paso a paso](docs/MICROSD.md).

[Documentación](docs/README.md) · [Colaborar](CONTRIBUTING.md) · [Informar un problema](https://github.com/JuanEGamerYT/DecoLibre/issues/new/choose) · [Licencia Apache 2.0](LICENSE)
