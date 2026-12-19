# Controladores Rockchip para Android 9

[DecoLibre](../../../README.md) · Estas instrucciones preparan fuentes para desarrolladores. Conservá el material de cada placa en una carpeta independiente.

Experimento aislado para R329Q_V8.1 con Mali-400. Se fijaron seis revisiones de la rama khadas-edge-pie de Khadas. El [compositor](https://github.com/khadas/android_hardware_rockchip_hwcomposer/blob/d19336e4764fdfdaa2bc7946c4f1521668b80191/Android.mk) contempla rk322x y atv. Revisar licencias individuales antes de redistribuir. Los hashes fijan las descargas observadas, no certifican su procedencia.

Desde la raíz del proyecto, en Bash con curl, Python 3 y jq

```bash
set -e
cache=$(mktemp -d)
jq -r 'to_entries[] | [.key,.value.commit] | @tsv' boards/r329q-v8.1/pie/sources.json |
while read -r name rev; do
    curl -fLsS "https://codeload.github.com/khadas/android_hardware_rockchip_$name/tar.gz/$rev" -o "$cache/$name.tar.gz"
done
python3 tools/stage_rk_hal.py "$cache"
```

La herramienta comprueba SHA-256 y genera una copia nueva en local. Prepara Utgard y selecciona la ruta DRM de OMX cuando BOARD_USE_DRM es true. Aquí DRM significa Direct Rendering Manager de Linux. El kernel de laboratorio habilita ION y DRM. El código original prioriza /dev/ion aun si se configura DRM. El cambio experimental elige /dev/dri/card0 para evitar depender del ioctl privado de ION. Se comprobó la coincidencia de GEM_GET_PHYS (0x04, dos campos de 32 bits) en los encabezados y su registro en el kernel. Queda por comprobar que el dispositivo y el tipo de búfer sean adecuados.

Para ensayar en una copia desechable de AOSP Pie, revisar primero los scripts de compilación externos, incluido Android.go. La preparación sustituye la llamada a compile_setup.sh por un encabezado con la revisión fijada para evitar cambios en los hooks de Git y la inclusión del nombre de usuario. Las fuentes preparadas corresponden a hardware/rockchip. No sobrescribir directorios existentes. Incluir BoardConfigHal.mk desde la configuración de placa y product-hal.mk desde el producto en esa copia. Los sufijos rk30board se basan en las bibliotecas originales. Confirmar la selección real al arrancar. No se activan en las compilaciones por defecto.

Falta resolver las dependencias de Rockchip, la implementación EGL/GLES de Mali, la compatibilidad de búferes, servicios HAL, firmware multimedia, rutas de audio y política SELinux. Las fuentes no se compilaron contra el árbol completo. No hay evidencia de arranque ni de decodificación.
