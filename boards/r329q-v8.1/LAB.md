# Laboratorio de compatibilidad de la R329Q

[DecoLibre](../../README.md) · Consultá primero la [ficha de hardware](README.md). Separá las observaciones del sistema de fábrica de los ensayos de Aurora.

Usamos la rama antigua de [Rockchip Linux](https://github.com/rockchip-linux/kernel/tree/6c04d006ae881944d32c19e68b992d0bd5ab4fde) para investigar los módulos de Android 7.1.2 que dependen de Linux 3.10.104. Es una base de comparación con fallos de seguridad pendientes. Ninguna salida de este laboratorio sirve para instalar Android ni para recuperar el equipo. Mantené los resultados en local/ fuera de Git.

## Repetir las pruebas

En Linux con Bash, Python 3.10+, ADB autorizado, GCC nativo, Make, curl, tar, bc, lzop, binutils, file, cpp, device-tree-compiler y el compilador cruzado arm-linux-gnueabihf-gcc. Se usó GCC 14 y binutils 2.44. Desde la raíz del repositorio, reemplazá IP y PUERTO por la dirección del equipo propio.

```bash
adb connect IP:PUERTO
python3 tools/deco.py IP:PUERTO
python3 tools/r329q_capture.py IP:PUERTO
adb disconnect IP:PUERTO
```

Guardá las dos rutas de salida como INVENTARIO y ARBOL. La segunda captura requiere la plataforma, versión de kernel, capacidad y tablas infrarrojas de esta variante. Ante una diferencia, revisá la placa y creá un perfil separado. El resto se ejecuta en la computadora sin ADB.

```bash
bash tools/r329q_kernel.sh --kernel
python3 tools/r329q_lab.py local/rk310/kernel "$ARBOL"
python3 tools/r329q_symbols.py "$INVENTARIO" local/rk310/out/vmlinux
```

Sin el argumento --kernel se preparan las fuentes y solo se compilan los objetos del mando y del controlador MMC. La variante DTB se genera aparte. Los detalles están en local/r329q-lab/comparison.json y los archivos .warnings. Revisá los avisos del compilador de árboles antes de cualquier integración.

## Resultados sobre la unidad de referencia

| Descripción | Propiedades iguales a la captura |
| --- | --- |
| rk3228a-box | 13 de 44 |
| rk3228a-box-2layer | 12 de 44 |
| r329q-lab | 44 de 44 |

Se reutilizaron datos de la misma captura para generar y comparar la variante. Esto comprueba la conversión de las nueve tablas del mando, las frecuencias, los parámetros de memoria y otras propiedades seleccionadas. Sigue pendiente resolver la diferencia entre la identificación RK3229 del árbol activo y la referencia RK3228A, verificar GPIO, alimentación, memoria y arranque real.

## Bibliotecas y módulos

Para comparar rutas y contenido con el [índice público de RK322x](https://github.com/D042888-2/android_vendor_rockchip_rk322x/tree/50c7170ecb4bd907059db37f09f4767b301f2d15), solo se descarga el listado de Git. Los archivos de la placa permanecen en la computadora.

```bash
curl -fsSL 'https://api.github.com/repos/D042888-2/android_vendor_rockchip_rk322x/git/trees/50c7170ecb4bd907059db37f09f4767b301f2d15?recursive=1' -o local/vendor.json
python3 tools/r329q_vendor.py "$INVENTARIO" local/vendor.json
```

De 42 archivos de system, nueve tienen el mismo identificador de objeto Git, 16 difieren y 17 carecen de equivalente en la misma ruta. Revisar especialmente hwcomposer, gralloc, OMX y el Wi-Fi SV6256P. La comparación por nombre de símbolos solo detecta dependencias faltantes. Sin CONFIG_MODVERSIONS tampoco hay comprobación de versiones de símbolos. No cargar módulos de fábrica sobre esta compilación.

Para avanzar hacia el [instalador en eMMC](README.md) todavía se necesitan el sistema Android de TV, soporte de arranque y recuperación comprobados, integración de los controladores y ensayos físicos sin tarjeta.

## Comprobación local del formato Rockchip

El [Makefile ARM de la referencia](https://github.com/rockchip-linux/kernel/blob/6c04d006ae881944d32c19e68b992d0bd5ab4fde/arch/arm/Makefile#L340-L354) permite separar el kernel y los recursos. Para ensayar ese formato en una Raspberry Pi, compilamos dos [herramientas de Rockchip](https://github.com/rockchip-linux/kernel/tree/9ead5f3cbd6e0abd0ac70002205993c953c227ea/scripts) desde fuentes con SHA-256 fijado. Esta prueba usa el DTB de laboratorio sin los logos de fábrica. Ejecutala después de compilar zImage y comparar el árbol.

```bash
python3 tools/r329q_pack.py
```

El script comprueba la cabecera ARM, el contenido del contenedor KRNL y su CRC. También extrae de nuevo el DTB y compara cada byte. Verifica los límites nominales del mapa de referencia, 12 MiB para kernel y 15 MiB para resource. Guarda ambos archivos y SHA256SUMS en una carpeta privada distinta en cada ejecución. Los tamaños y el formato por sí solos no demuestran qué acepta el cargador. No grabes estos archivos en la tarjeta ni en la eMMC.

### Ejecución local en Raspberry Pi 5

Se compiló Linux ARM 3.10.104 con rockchip_defconfig. En vmlinux se encontraron los 209 nombres que requiere ssv6x5x.ko y los 122 de vcodec_service.ko. El kernel de referencia ya integra vcodec_service. Revisá el arranque original y la interfaz de video antes de elegir una sola implementación.

La prueba generó kernel.img de 8 452 252 bytes y resource.img de 72 192 bytes. Se verificaron el CRC, la extracción del DTB y las sumas SHA-256 locales. El resultado puede variar entre compilaciones. El enlazador informó segmentos con permisos de lectura, escritura y ejecución y una referencia de dvfs_temp_limit_normal a cpu_up en una sección de inicialización. Quedan pendientes su revisión y las pruebas físicas. Esta compilación carece de un sistema Android y de un instalador.
