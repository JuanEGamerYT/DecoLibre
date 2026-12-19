# Android 9 para la R329Q V8.1

[DecoLibre](../README.md) · Empezá por el [flujo de compilación](PIE-CLOUD.md). Los resultados históricos de esta página describen componentes separados.

El objetivo es un sistema de TV ARMv7 para la R329Q_V8.1 con RK3228A y 1 GiB de RAM. La compilación de Android selecciona **user**, sin acceso root añadido. Se utiliza la configuración de poca memoria de Android 9. El rendimiento real está pendiente de medición.

**No hay una ROM instalable.** Los dos trabajos en [GitHub Actions](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/decolibre9.yml) se ejecutan en servidores estándar. Elegí Run workflow sobre main. Para generar la imagen de sistema en otro trabajo, seguí la [guía de compilación en la nube](PIE-CLOUD.md).

| Trabajo | Resultado | Alcance |
| --- | --- | --- |
| android9 | DecoLibre9-producto-ARM | Fuentes propias del producto y APK de desarrollo de la pantalla de inicio, compilado con la API 28. No incluye el resto del código de AOSP. |
| linux44 | DecoLibre9-Linux44-laboratorio | Kernel ARM, fuentes originales, configuración, script de compilación y comparación de dos placas de referencia. No incluye un arranque Android. |

Descomprimí cada archivo en una carpeta independiente y ejecutá `sha256sum -c SHA256SUMS` en ella. Las firmas de los APK de laboratorio son efímeras. No uses estos archivos con una herramienta de flasheo ni para reemplazar el inicio de un equipo con otra firma.

## Construcción de system.img

El destino de desarrollo usa la [base pública de TV de Pie](https://android.googlesource.com/device/google/atv/+/android-9.0.0_r61/products/atv_base.mk), el teclado LatinIME de AOSP y el inicio DecoLibre. El manifiesto de la aplicación se adapta a la API 28 en una copia temporal. El perfil [go_defaults_common](https://android.googlesource.com/platform/build/+/android-9.0.0_r61/target/product/go_defaults_common.mk) configura las aplicaciones para poca memoria. La [configuración de placa](../system/pie/BoardConfig.mk.in) selecciona ARMv7, Binder de 64 bits y un máximo de 3 GiB para system. El límite corresponde a 6 291 456 sectores de 512 bytes.

Pie permite [integrar vendor en system](https://android.googlesource.com/platform/build/+/android-9.0.0_r61/core/envsetup.mk). El producto usa `TARGET_COPY_OUT_VENDOR := system/vendor` y desactiva la exigencia de Treble completo. El [ramdisk de AOSP](https://android.googlesource.com/platform/system/core/+/android-9.0.0_r61/rootdir/Android.mk) debe generar el enlace de /vendor a /system/vendor. Hay que comprobarlo en el arranque final. El objetivo systemimage excluye el kernel, que se compila por separado.

Se inspeccionó sin montar la imagen [v123 ARM A-only vanilla nosu](https://github.com/phhusson/treble_experimentations/releases/tag/v123). Aunque es API 28, es una GSI userdebug con Launcher3, depende de un proveedor externo y contiene /xbin/su. La presencia del archivo no demuestra acceso root funcional. Queda descartada para DecoLibre.

Desde el repositorio completo de DecoLibre, con una máquina Linux x86-64 preparada para AOSP 9 y Repo, en un directorio nuevo y con almacenamiento suficiente para el código y los resultados, el procedimiento experimental es el siguiente.

```bash
AOSP="$HOME/decolibre-aosp-pie"
mkdir "$AOSP" && (
    cd "$AOSP" &&
    repo init -u https://android.googlesource.com/platform/manifest -b android-9.0.0_r61 --depth=1 &&
    repo sync -c -j4
) && bash tools/build_pie.sh "$AOSP"
```

El script comprueba cuatro archivos de la etiqueta fijada, prepara device/decolibre/pie y selecciona decolibre9_arm-user. Pide systemimage y comprueba el tipo de compilación y la existencia del APK. El resultado esperado está bajo out-decolibre9. El [trabajo en Ubuntu 24.04](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50203726763) completó las 45 085 tareas del objetivo systemimage. En ese entorno también se necesitan los ajustes de las herramientas de compilación descritos en la guía de la nube. El resultado sigue siendo una imagen parcial de laboratorio. No incluye aplicaciones propietarias, certificación ni claves de producción.

## Laboratorio de hardware

El script `bash tools/linux44.sh` descarga las [fuentes de Rockchip](https://github.com/rockchip-linux/kernel/tree/9ead5f3cbd6e0abd0ac70002205993c953c227ea), comprueba su SHA-256, ajusta tres secciones de ensamblador y usa rockchip_aarch32_defconfig. Las dependencias están en el flujo de Actions. El objetivo de Android del kernel es 0x09000000. Los controladores integrados incluyen Mali 400, HDMI, MMC, video, Ethernet y el receptor PWM. Hay que probarlos físicamente.

Para comprobar los mandos, utilizá la captura privada de [propiedades por ADB](../boards/r329q-v8.1/LAB.md) y ejecutá lo siguiente desde la raíz del repositorio.

```bash
python3 tools/pie_board.py local/pie-kernel/linux "$ARBOL"
```

La prueba compiló y leyó nueve perfiles y 236 asignaciones de teclas. Desactiva en el DTB experimental las radios y el bus SDIO de la referencia AP6335. La eMMC y la microSD son otros controladores. El DTB se guarda en local/ y no se distribuye.

Para estudiar el Wi-Fi, usá las fuentes del [controlador SV6256P para RK322x](https://github.com/paolosabatino/ssv6x5x/tree/a3e896fe70bb9425280af46a4d1aa9ef12644168) después de compilar el kernel.

```bash
git clone https://github.com/paolosabatino/ssv6x5x.git local/ssv-source
bash tools/pie_wifi.sh local/pie-kernel local/ssv-source
```

El script trabaja en una copia de la revisión indicada, compila sin instalar y comprueba los CRC de los símbolos requeridos contra Module.symvers. El firmware ssv6x5x-sw.bin coincide por SHA-256 con el del equipo. Las rutas de configuración difieren entre Linux y Android. Queda por validar la alimentación, los pines, la carga de firmware y la interfaz de red. No se deben reutilizar módulos del kernel 3.10.104.

## Bloqueos para instalar

El DTB experimental elimina el montaje de /dev/block/by-name/vendor de la referencia Rockchip. La prueba local con fdtget confirmó un solo montaje temprano, system en ext4 con ro y verify. Queda pendiente validar la ruta del bloque, la firma y el ramdisk en el equipo. La [tabla de la unidad original](../boards/r329q-v8.1/reference.json) carece de esa partición y Android 7 usa /system/vendor. Hace falta una implementación de proveedor compatible con Android 9, incluidos gráficos, audio y video, así como un diseño de almacenamiento y arranque validado. No se ha comprobado que el cargador original acepte la imagen ni que se pueda restaurar el sistema. El instalador por microSD queda pendiente de estas pruebas.

Antes de publicar una ROM se deben comprobar recuperación, dos arranques sin tarjeta, persistencia, HDMI, mando, red, audio y decodificación. El acceso a servicios de video requiere ensayos independientes. Android 9 y esta rama del kernel son antiguos. No uses cuentas personales durante las pruebas de laboratorio.

<details>
<summary>Historial de pruebas y resultados técnicos</summary>

## Evidencia local de la primera compilación

Se generó zImage 4.4.194 en la Raspberry Pi y en Actions con la misma configuración de kernel. Esta habilita zRAM y el controlador de baja memoria. Falta decidir el tamaño de zRAM y medir el uso de memoria. Los registros incluyen avisos del enlazador sobre segmentos RWX y símbolos comunes que requieren revisión. El APK de API 28 pasó la comprobación de firma. Se verificó el contenido de las fuentes del producto contra la copia local.

El módulo ssv6x5x.ko se recompiló contra el kernel local terminado. Coincidieron los CRC de las 220 dependencias y de module_layout. Este resultado depende de la configuración concreta del kernel y no comprueba la carga, la conectividad ni la suspensión. El módulo y las tablas originales del mando permanecen fuera del repositorio.

</details>
