# Laboratorio · Arranque por tarjeta

[DecoLibre](../README.md) · Si ya tenés una imagen completa, seguí la [guía para usuarios](MICROSD.md). Esta página conserva el procedimiento original de desarrollo y los resultados de esa prueba.

Este ensayo usa una tarjeta para probar el arranque antes de diseñar un instalador interno. La imagen de laboratorio carece de instalador. No la escribas en la eMMC. Una tarjeta con el cargador equivocado puede impedir el arranque y el cargador se ejecuta antes de las restricciones de Linux.

## Qué contiene

- AOSP android-9.0.0_r61, ARMv7, API 28, variante user y DecoLibre9Home. Sin aplicaciones de Google, certificación ni claves de producción.
- Linux 4.4.194 con un árbol para la R329Q_V8.1, RK3228A, 1 GiB DDR3 y SV6256P. La referencia de la placa por sí sola no determina el cableado.
- Arranque experimental con U-Boot RK322x de Armbian, extlinux, zImage, DTB y ramdisk. El DTB desactiva el controlador de la eMMC en Linux. La tabla de montaje pide system en solo lectura con dm-verity. Las claves públicas de desarrollo de AOSP permiten detectar daños accidentales y cualquiera puede volver a firmar con ellas.
- Partición ext4 de 768 MiB llamada dl9labdata en la tarjeta. Los datos persistirían sin cifrar en una tarjeta física. Usar exclusivamente datos de prueba, sin cuentas ni claves personales. Gráficos por software con SwiftShader y salida de audio experimental por HDMI. No hay validación de aceleración Mali, reproducción protegida ni conectividad Wi-Fi.

El compositor usa el compilador JIT de SwiftShader. En esta variante se habilita execmem sólo para SurfaceFlinger como permiso adicional y se permite al asignador gráfico usar el framebuffer. Se mantiene SELinux en modo enforcing durante las pruebas de Android. Esta política es exclusiva del laboratorio. Revisarla antes de usar otro controlador gráfico.

## Reproducción en laboratorio

1. En [Pie experimental](../.github/workflows/pie-cloud.yml), activar ram_lab y dejar ram_only desmarcado para generar el sistema con su ramdisk. La opción ram_only sirve para repetir pruebas del inicio sin recompilar el sistema. Conservar el manifiesto de fuentes y comprobar SHA256SUMS antes de descomprimir el sistema. Comparar también el SHA-256 del sistema crudo con el registro de compilación.
2. Obtener el árbol privado de infrarrojos y las propiedades de la placa original con autorización. Conservar los archivos binarios tal cual, sin convertir las celdas a texto. Revisar las comprobaciones de [ram_board.py](../tools/ram_board.py). Un perfil diferente requiere revisar el cableado. Mantener fuera de Git los volcados y binarios.
3. En Linux, con dtc, e2fsprogs, gdisk, veritysetup y Python 3.11 con cryptography, ejecutar desde la raíz del proyecto con las rutas locales correspondientes.

```bash
python3 tools/ram_board.py "$LINUX" "$IR" "$PLACA"
python3 tools/ram_sd.py "$UBOOT" "$ZIMAGE" "$RAMDISK" "$DTB" "$IR" "$SYSTEM"
```

El segundo paso acepta el binario u-boot-rk322x-with-spl.bin del paquete de Armbian 26.11.6 identificado por el hash del script. Crea un archivo bajo local/ y verifica la copia de cada componente. No recibe un dispositivo de destino.

## Criterio para pasar a instalación interna

Antes de la prueba física se necesita un respaldo íntegro de la eMMC, una copia fuera de la tarjeta y una vía de recuperación comprobada. Registrar la variante de memoria y cada resultado sin publicar datos privados. Verificar arranque en frío, control remoto, HDMI, audio, Ethernet, Wi-Fi, reproducción, memoria y reinicios. Probar YouTube y Netflix por separado, incluyendo reproducción real. Para una versión instalable también se requiere comprobar la restauración y el arranque físico sin tarjeta. La compilación y el emulador por sí solos no validan la placa.

## Prueba ARM sin placa

Usar un kernel de prueba separado, compilado con ARCH_VIRT, ARM_ARCH_TIMER, SERIAL_AMBA_PL011 y su consola, VIRTIO_MMIO, VIRTIO_BLK, VIRTIO_INPUT, HW_RANDOM_VIRTIO, FB_SIMPLE, RTC_DRV_PL031 y DUMMY integrados. Dejar DRM_VIRTIO_GPU desactivado para que simplefb ocupe fb0. El script usa QEMU ARM 10.0, CPU Cortex-A7, RAM de 1 GiB, disco con escrituras en una copia temporal descartable y red desconectada. Omite en la máquina virtual la llamada de inicialización SIP exclusiva de Rockchip. La prueba carga el kernel y el ramdisk directamente, por lo que deja fuera U-Boot, el controlador SD real y los periféricos de la placa.

```bash
bash tools/arm_test.sh "$IMAGEN_SD" "$RAMDISK" "$KERNEL_VIRTUAL" "$DTB"
```

La ejecución dura hasta 15 minutos y guarda un registro privado bajo local/. El verificador busca el montaje de system mediante dm-verity, el inicio de Zygote y la acción sys.boot_completed=1 en orden. Rechaza registros con fallos de servicios esenciales. Aun con ese resultado hay que comprobar la interfaz y la reproducción.

<details>
<summary>Historial de pruebas y resultados técnicos</summary>

## Resultado del 18 de diciembre de 2026

Usamos el [sistema de la ejecución 50230611106](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50230611106) y el [ramdisk de la ejecución 50244221011](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50244221011). La verificación local comprobó la firma de desarrollo, el árbol SHA-256 de dm-verity, la tabla GPT y la lectura de cada componente. El kernel rechazó la extensión FEC y Android montó el sistema con dm-verity sin corrección de errores.

| Comprobación | Resultado |
| --- | --- |
| Dos arranques virtuales desde datos limpios | sys.boot_completed=1 a los 82 y 115 segundos del reloj del invitado |
| Inicio de Android, Keymaster y compositor | Sin reinicios de estos servicios en los registros finales |
| Pantalla 1280 × 720 | Se vio el menú al enviar una flecha. Antes de la entrada hubo una pantalla negra. Falta validar la aparición automática |
| Teclado virtual | Movimiento de foco, apertura del selector y cambio a Kanji simple |
| Aplicaciones y red | Entorno sin red. Los mosaicos locales de YouTube no demuestran reproducción |
| Tarjeta real, eMMC y recuperación | Sin ensayar |

Los registros y las imágenes completas permanecen en local/. Los números de ejecución identifican las pruebas incluso después de que caduquen los artefactos temporales de GitHub.

</details>
