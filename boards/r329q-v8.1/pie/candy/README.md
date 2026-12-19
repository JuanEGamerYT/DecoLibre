# Candy V0.2 · Inicio de Android 9

[Volver al proyecto](../../../../README.md) · Archivo de la prueba de arranque por software en R329Q_V8.1.

Candy usa SwiftShader y gralloc.default. La prueba anterior con gralloc de Rockchip y EGL Mali produjo nueve informes de cierre de SurfaceFlinger al pedir el servicio de composición. La causa interna del fallo de ese servicio aún requiere registros. Esta configuración evita el camino problemático sin acreditar aceleración de la GPU.

## Dos etapas

1. El initramfs dibuja el logo y tres puntos fijos en el framebuffer disponible y entrega PID 1 a Android.
2. El servicio bootanim usa una superficie de 1280 × 720 tras iniciar SurfaceFlinger. El programa dibuja por CPU y resalta un punto cada medio segundo, sin exigir ejecución de código JIT. Un punto que cambia confirma actividad del proceso gráfico, no que todas las aplicaciones estén listas. El servicio termina cuando Android solicita su salida o tras un máximo de 2400 cuadros. Puede haber un intervalo negro en la transición.

## Compilar los componentes

Desde este directorio, con Python 3, Pillow, DejaVu Sans, binutils y GCC cruzado para ARM de 32 bits, ejecutá lo siguiente en una carpeta de trabajo privada.

```sh
./build.sh /ruta/privada/system/lib /ruta/nueva/salida
```

Las cuatro bibliotecas de enlace deben proceder de la misma compilación ARM32 de Pie. El programa usa llamadas internas de libgui de esa versión. No se garantiza compatibilidad con otras ABI. Confirmá las firmas de las funciones antes de portar a otra versión. Conservá las bibliotecas y claves fuera del repositorio.

La salida contiene splash para el initramfs y bootanimation para /system/bin. La imagen de laboratorio usa rdinit=/splash, debug.sf.nobootanimation=0, permiso 0755 y contexto bootanim_exec en el ejecutable del sistema. Volvé a generar y verificar dm-verity después de cualquier cambio de system. El script solo compila los dos ejecutables.

## Validación

En una copia descartable de QEMU comprobá ambos dibujos, el avance de los puntos, sys.boot_completed y la llegada al asistente. En la placa comprobá además HDMI, mando, Ethernet, Wi-Fi y reproducción. La imagen de laboratorio usa claves de desarrollo. No hay certificación ni proveedor de Widevine validado. No uses cuentas personales.
