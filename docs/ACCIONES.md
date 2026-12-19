# Otros trabajos de GitHub Actions

[DecoLibre](../README.md) · Para compilar Aurora, seguí la [guía de Android 9](PIE-CLOUD.md). Acá se documentan ensayos anteriores y componentes independientes.

En la [pestaña Actions del proyecto](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/tv-lab.yml), elegí **Run workflow** y seleccioná **main**. Para lanzarlo necesitás permiso de escritura en el repositorio. Al finalizar, abrí la ejecución y descargá los artefactos. Para comprobar las sumas en Linux, descomprimí cada ZIP en su propia carpeta y ejecutá `sha256sum -c SHA256SUMS` dentro de ella.

| Artefacto | Qué contiene | Retención |
| --- | --- | --- |
| DecoLibre-TV-APK-y-fuentes | APK de desarrollo, archivos propios del producto de TV para AOSP 16 y guía | 7 días |
| Linux-ARM-laboratorio | zImage ARM de referencia 3.10.104, configuración, fuentes y script de parches | 3 días |

El flujo usa servidores estándar con permiso de lectura. No accede a la red local, al deco, a claves personales ni a archivos extraídos. La firma de depuración puede cambiar entre ejecuciones. El APK puede requerir la misma firma de la versión instalada para actualizarse. Guardá tus perfiles antes de desinstalar una versión.

**No grabes los artefactos en la microSD ni en la eMMC.** El kernel se compila con rockchip_defconfig. El archivo de fuentes de TV solo contiene device/decolibre/tv. Falta el resto de Android, el soporte específico de la placa y el instalador. La versión de Android del proyecto y el kernel de referencia se estudian por separado.

<details>
<summary>Historial de pruebas y resultados técnicos</summary>

## ¿Conviene Android 9 u 11?

La generación de Android afecta la adaptación de controladores y el costo de compilación. El [servidor estándar de GitHub](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) publica 14 GB de almacenamiento y 16 GB de RAM para Linux x64 en repositorios públicos. El [flujo dedicado a Android 9](PIE-CLOUD.md) completó systemimage en un servidor estándar con más espacio disponible que el valor de referencia. Las cifras de [la guía de AOSP](https://source.android.com/docs/setup/start/requirements) corresponden a la versión reciente y no son mediciones de Android 9 u 11.

| Fuente probada o inspeccionada | Qué cambia para la R329Q_V8.1 |
| --- | --- |
| [Android 9, TV ARM A-only](https://android.googlesource.com/device/google/atv/+/android-9.0.0_r61/products/treble_atv_common.mk) | Exige Treble y menciona archivos de vendor/google. La placa de fábrica carece de una implementación Treble. |
| [Android 11, TV ARM](https://android.googlesource.com/device/google/atv/+/android-11.0.0_r48/products/aosp_tv_arm.mk) | Usa particiones dinámicas y componentes del emulador. Hace falta sustituir la configuración del proveedor. |
| [Android 16, TV ARM](AOSP_TV.md) | El producto genérico permite desarrollar la interfaz. La GSI no es compatible con el Android original de la placa. |

La [matriz de Android](https://android.googlesource.com/platform/hardware/interfaces/+/android-11.0.0_r48/compatibility_matrices/Android.bp) incluye Linux 4.4, 4.9 y 4.14 para P, y 4.14, 4.19 y 5.4 para R. Esto orienta un port nuevo y no determina qué puede arrancar una ROM experimental. Linux 3.10.104 queda fuera de esas listas.

### Prueba de placas de referencia con Linux 4.4

Usá el [árbol de Rockchip en esta revisión](https://github.com/rockchip-linux/kernel/tree/9ead5f3cbd6e0abd0ac70002205993c953c227ea), cpp y device-tree-compiler. Ejecutá `bash tools/compare_rk44.sh /ruta/al/kernel`. El script compila dos árboles temporales sin grabarlos en el hardware. El compilador emitió advertencias que deben revisarse antes de integrar cambios.

| Propiedad | RK3228 EVB | RK3229 EVB Android | Kanji observado |
| --- | --- | --- | --- |
| SD, SDIO, eMMC en bits | SD y SDIO desactivados, eMMC 8 | 4, 4, 8 | 4, 4, 8 |
| HDMI y PWM del mando | Desactivados | Activos | Activos |
| Perfiles del mando | 0 | 3 | 9 |
| Wi-Fi declarado | Sin dato | AP6335 | SV6256P con ssv6x5x |

La referencia RK3229 sirve para investigar un port de Android 9. La serigrafía del chip real indica RK3228A. Queda por validar memoria, pines, Wi-Fi, video y arranque. No reutilices módulos compilados para Linux 3.10 en Linux 4.4. Ambas ramas son antiguas y requieren revisión de seguridad antes de usarlas con cuentas personales.

</details>
