# Revisar dependencias de una imagen Android

[DecoLibre](../README.md) · Esta revisión estática ayuda a detectar bibliotecas ausentes antes de arrancar la placa.

Desde Linux con Python 3, e2fsprogs y binutils, ejecutá como usuario común en un entorno aislado. Para imágenes sparse usá primero simg2img hacia un archivo nuevo. Indicá la carpeta privada system/lib extraída de tu propio equipo.

```bash
python3 tools/audit_system.py local/system.img --lib local/system/lib > local/informe.json
```

El análisis usa debugfs de solo lectura y readelf. No monta la imagen ni ejecuta los programas de Android. El código 2 indica rechazo por el filtro de imagen o dependencias pendientes. Un 0 solo significa que pasó el filtro. No comprueba autenticidad, SELinux, versiones de símbolos, espacios de nombres de Android, llamadas al kernel ni funcionamiento físico. La detección de su solo cubre bin y xbin.

La búsqueda prioriza /lib de la imagen (la raíz de system), luego la raíz de la carpeta privada. Las bibliotecas encontradas en subdirectorios se analizan como consumidores. La herramienta informa las dependencias ausentes, las referencias globales pendientes tras consultar proveedores directos y las que siguen pendientes al recorrer el grafo completo. El resultado depende de las rutas incluidas.

## Resultado en R329Q_V8.1

Comparación estática con [Pie v123 ARM A-only vanilla nosu](https://github.com/phhusson/treble_experimentations/releases/tag/v123), descartada por su diseño Treble, userdebug, interfaz y presencia de xbin/su. Se analizaron 22 bibliotecas ARM locales, incluyendo libaudioroute.so, libgralloc_priv_omx.so y libion.so del sistema original.

| Consumidor original | Símbolo pendiente al recorrer dependencias |
| --- | --- |
| gralloc y hwcomposer de rk30board | ion_get_phys |
| libomxvpu_dec y libomxvpu_enc | android::Fence::~Fence() en su variante D1 |

La referencia a __android_log_vprint del gestor OMX se resuelve indirectamente. La libion del fabricante exporta ion_get_phys. En el [controlador Rockchip 4.4](https://github.com/rockchip-linux/kernel/blob/9ead5f3cbd6e0abd0ac70002205993c953c227ea/drivers/staging/android/ion/rockchip/rockchip_ion.c) se registra ion_device_create(NULL). Hace falta verificar la interfaz efectiva del kernel antes de considerar reutilizar esa biblioteca. Reemplazar la biblioteca global de Pie podría romper otros clientes.

Para el producto propio se deben compilar o adaptar las capas de gráficos y video contra las interfaces de Pie y el controlador de memoria del kernel elegido. Repetir el análisis sobre esa compilación. Estos hallazgos corresponden a la imagen comparada y no predicen por sí solos el comportamiento de otra ROM.

[Preparar las fuentes experimentales de gráficos, audio y video](../boards/r329q-v8.1/pie/README.md)
