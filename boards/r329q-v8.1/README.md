# Placa de referencia · R329Q_V8.1

[DecoLibre](../../README.md) · Fecha impresa en la placa · 2020‑06‑15. Confirmá también las inscripciones de los chips.

Objetivo físico de DecoLibre. La identificación combina inscripciones de una unidad KJ-SMART4KPLUS, propiedades ADB y el árbol de dispositivos del kernel en ejecución. El procesador está marcado RK3228A. El valor de compatibilidad RK3229 por sí solo no identifica el silicio. Los cuatro chips DDR3 de 2 Gb y los dos rangos de RAM del árbol (132 + 891 MiB) son coherentes con 1 GiB nominal. La eMMC es de 8 GB comerciales.

| Nodo observado | Función | Bus |
|---|---|---|
| rksdmmc@30000000 | Tarjeta SD, detección por GPIO | 4 bits |
| rksdmmc@30010000 | SDIO, WiFi SV6256P | 4 bits |
| rksdmmc@30020000 | eMMC, sistema y datos del Android de fábrica | 8 bits |
| pwm@110b0030 | Receptor infrarrojo, nueve tablas | PWM |

## Qué falta para la imagen

El objetivo es **instalar en la eMMC**. La microSD transportaría el instalador una sola vez. El sistema, los datos y el arranque deben quedar en la placa. No hay instalador ni procedimiento de escritura validado. Escribir una imagen equivocada puede borrar los datos y dejar el equipo sin arranque.

1. Obtener del fabricante un paquete de soporte compatible con la revisión impresa y la DDR3, el arranque, el kernel y los componentes de TV. Determinar qué se puede compilar y redistribuir. Para el camino certificado hace falta una versión autorizada por el fabricante y Google. No hay evidencia de que el recovery del equipo acepte imágenes de terceros.
2. Comprobar el modo de instalación por tarjeta que admite el cargador original, los requisitos de firma y la recuperación. Antes de escribir, probar la restauración de la versión de fábrica en una unidad de laboratorio. Un inventario de archivos no permite restaurar la eMMC.
3. Construir y ensayar por separado el instalador y el sistema interno. El destino debe identificarse por controlador, capacidad y tabla de particiones, nunca solo por el número mmcblk. El [mapa observado](reference.json) expresa start y sectors en sectores de 512 bytes. La partición system original tiene 3 GiB. Una imagen moderna con otra distribución requiere un diseño específico.
4. Para un prototipo AOSP, integrar system/product.mk en un árbol de TV compatible. Revisar kernel, módulos, HAL, políticas de acceso y montaje. La [fstab de eMMC de referencia](https://github.com/D042888-2/android_device_rockchip_rk322x/blob/f33a129bfab6d9cc87184ee3bf032224801fa446/fstab.rk30board.bootmode.emmc) usa ff520000. El Kanji usa 30020000. El módulo WiFi observado declara vermagic 3.10.104 SMP preempt mod_unload ARMv7 p2v8. Hay que comprobar el ABI y las dependencias completas.
5. En la unidad de laboratorio, validar la instalación, retirar la tarjeta con el equipo apagado y hacer al menos dos arranques en frío. Confirmar la versión instalada, persistencia de los datos, recuperación y ausencia de dependencias externas. Probar HDMI, mando, suspensión, audio, Ethernet, WiFi y decodificación H.264, HEVC y VP9. Registrar la certificación real por separado.
6. Publicar solo artefactos redistribuibles con identificación inequívoca de placa, licencias, fuentes necesarias, instrucciones, firma, SHA-256 y resultados de las pruebas.

### Comprobaciones de solo lectura

- `python3 tools/check_emmc.py ruta/a/fstab` valida un fragmento de cinco montajes del diseño antiguo por nombre. Rechaza destinos extra y comprueba que system sea de solo lectura. No valida un instalador ni una fstab moderna.
- `python3 tools/deco.py IP:PUERTO --montajes` comprueba los montajes activos de system, data y cache en el diseño original, y la ausencia de una segunda tarjeta MMC o SD visible. No prueba por sí solo el origen del cargador. El resultado ya era positivo en Android de fábrica.
- Dos lecturas consecutivas de la unidad original coincidieron en 60 archivos y 14 particiones. Las nueve tablas de infrarrojos incluyen una propiedad de código y otra de teclas por perfil. Los datos privados y los archivos propietarios permanecen locales.

## Componentes que hay que conservar o adaptar

- Audio, gráficos y CEC usan HAL rk30board. La GPU usa libGLES_mali. El video usa OMX y MPP. La presencia de las bibliotecas no garantiza que sirvan con otra versión de Android.
- El sistema actual carga ssv6x5x. El [controlador comunitario](https://github.com/paolosabatino/ssv6x5x) apunta a kernel 4.4 y requiere adaptación. El [proyecto MPP](https://github.com/rockchip-linux/mpp) incluye RK3228 y RK3229.
- [EducaBox](https://github.com/educabox/educabox/blob/main/boxes/mxqpro4k5g-cinza.md) documenta la misma combinación de placa y WiFi con Linux. No constituye una prueba de arranque de Android TV.
