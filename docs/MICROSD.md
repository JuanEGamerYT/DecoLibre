# Probar DecoLibre desde una microSD

[Inicio](../README.md) · [Revisión de placa](../boards/r329q-v8.1/README.md) · [Descargas](https://github.com/JuanEGamerYT/DecoLibre/releases)

**Para Aurora V0.3** generá primero la [imagen local con Multitool](https://github.com/JuanEGamerYT/DecoLibre/tree/v0.3-aurora-preview/aurora/sd). El archivo que se graba es `DecoLibre-Aurora-V0.3-R329Q.img`. Compará su suma con `IMAGEN.sha256` y seguí desde el paso 3 con una microSD vacía de al menos 8 GB.

## Antes de grabar

1. Confirmá la revisión de la placa y el tipo de memoria. Si tu equipo no figura en las notas de la versión, no uses esa imagen.
2. Buscá un archivo identificado como **imagen completa para microSD** y su suma SHA‑256. Si solo hay código fuente, un APK, un paquete para emulador, `system.img` o `ramdisk.img`, detenete. Ninguno de esos archivos prepara por sí solo una tarjeta arrancable.
3. Respaldá la tarjeta y confirmá que podés recuperar el sistema original. Usá un lector y una tarjeta vacía de la capacidad indicada en la versión. Desconectá otras unidades extraíbles para evitar confusiones.
4. Verificá la suma del archivo indicado en las notas. En PowerShell usá `Get-FileHash .\archivo.zip -Algorithm SHA256` y en Linux `sha256sum archivo.zip`. Sustituí el nombre de ejemplo. Si difiere de la publicada, descartá la descarga.
5. Si la imagen viene comprimida, descomprimí el paquete hasta obtener el archivo de disco `.img`. Copiarlo como archivo a una tarjeta formateada no la prepara para el arranque.

## Elegí una herramienta

**Se borrará todo el contenido del destino.** Confirmá el nombre y la capacidad antes de empezar.

| Herramienta | Pasos |
| --- | --- |
| [Rufus para Windows](https://rufus.ie/es/) | Elegí la microSD en Dispositivo, seleccioná la imagen y pulsá Empezar. Si ofrece elegir, usá el modo de imagen DD. Si el lector no aparece, probá otra herramienta. |
| [Raspberry Pi Imager](https://www.raspberrypi.com/software/) | Seleccioná la opción de imagen personalizada, abrí el archivo y elegí la tarjeta. Omití la personalización de Raspberry Pi OS. Escribí y esperá la verificación. |
| [balenaEtcher](https://etcher.io/) | Usá Flash from file, Select target y Flash. Dejá que finalice la validación. |

## Qué pasa con las particiones

El archivo de disco incluye la tabla de particiones. **No crees, montes ni redimensiones particiones a mano.** La de arranque contiene el kernel y la configuración de hardware. Android monta el sistema y sus datos al encender. Algunas variantes de laboratorio añaden una partición de aplicaciones. La distribución exacta depende de la versión.

En Windows puede verse solo el arranque o aparecer un pedido de formateo para los volúmenes Linux. Cancelalo. En Linux, `lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS` muestra los volúmenes sin escribir en ellos. Para inspeccionar el arranque, abrí únicamente ese volumen desde el gestor de archivos y expulsá la tarjeta al terminar.

## Primer encendido y vuelta atrás

Con el deco sin alimentación, insertá la tarjeta, conectá HDMI, seleccioná la entrada del televisor y encendé. Seguí los tiempos y las señales de arranque de la versión. Si no aparece imagen, anotá si el televisor detecta señal, el último logo y el tiempo transcurrido. No actives opciones de instalación o borrado interno.

Para volver al sistema original en una prueba exclusiva desde microSD, apagá el deco, desconectá la alimentación, retirala y volvé a encender. La preview usa software antiguo y datos de laboratorio sin cifrar. Evitá cuentas personales.
