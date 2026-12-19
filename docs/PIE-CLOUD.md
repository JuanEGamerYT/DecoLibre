# Compilar Android 9 en GitHub Actions

[DecoLibre](../README.md) · Para reproducir Aurora, elegí la rama de la versión que contiene el trabajo Pie, activá media_lab y ram_lab y dejá ram_only desactivado. Los artefactos son piezas de desarrollo.

El [trabajo experimental de system.img](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/pie-cloud.yml) usa un servidor Linux x86-64 estándar de GitHub en un repositorio público. Se puede iniciar con Run workflow después de que el flujo esté en la rama principal. Cada intento parte de cero. No usa una Raspberry, WSL ni un servidor pago del usuario.

<details>
<summary>Historial de pruebas y resultados técnicos</summary>

El primer [sondeo con Ubuntu 24.04](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50177823443) midió cuatro procesadores virtuales, 15 GiB de RAM visibles, 3 GiB de intercambio y 85 GiB disponibles en el disco raíz. /mnt compartía ese disco. La disponibilidad varía. GitHub [documenta 14 GB para el servidor estándar](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) y [limita cada trabajo a seis horas](https://docs.github.com/en/actions/reference/limits).

## Primera generación de la imagen

La [ejecución 50203726763](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50203726763) del 18 de diciembre de 2026 UTC completó las 45 085 tareas de Ninja para `decolibre9_arm-user`. El trabajo completo duró 1 h 24 min 23 s. La compilación de Android ocupó 1 h 13 min 59 s. Se usó el código de [bb96901](https://github.com/JuanEGamerYT/DecoLibre/tree/bb969018e0dff0ab3cb1dd9af1ba580451ec0602).

| Momento | Espacio libre |
| --- | --- |
| Inicio | 89 GiB |
| Tras preparar el servidor | 121 GiB |
| Tras descargar las fuentes | 79 GiB |
| Tras retirar los objetos Git | 92 GiB |
| Final | 43 GiB |

SHA-256 del archivo system.img descomprimido en esa ejecución

```text
2b5c6819043a673a6f68db89f76a3eca69f0654f0b89338dec469f28ec06a813
```

El número de compilación y las marcas de tiempo pueden cambiar en otra ejecución. Verificá cada descarga con sus propias sumas. Los artefactos caducan aunque se conserve el código.

## Compatibilidad del servidor

- Clang de Pie requiere libtinfo5. Se verifican los paquetes de compatibilidad por SHA-256.
- Flex 2.5.39 usa la configuración regional C solo en su lanzador. Se prueba con el analizador de SELinux.
- Las herramientas de Android empaquetadas como ZIP requieren Python 2.7 con zlib. Se compila una copia temporal y se prueban sus módulos antes de sincronizar.
- Para los archivos de imagen de ART, [el ajuste del host](../tools/cloud_art.py) solicita la dirección exacta con MAP_FIXED_NOREPLACE en Linux x86-64. Una dirección ocupada provoca un error. Se verifica la revisión original y el preprocesador excluye el cambio al compilar para Android.

## Qué se prueba

1. Eliminar herramientas innecesarias exclusivamente en la máquina virtual descartable. El control inicial de 65 GiB es una estimación para evitar descargas inútiles. No garantiza que el sistema quepa.
2. Verificar el lanzador Repo y el manifiesto de android-9.0.0_r61 mediante SHA-256. Descargar el grupo predeterminado de Linux sin macOS y omitir 19 proyectos de otras placas y herramientas. El ensayo local enumeró 639 proyectos. Se conserva el SDK de AOSP.
3. Sincronizar con profundidad uno y cuatro conexiones, sin paquetes de historial. Registrar las revisiones resueltas y retirar los objetos Git de la copia temporal.
4. Seleccionar decolibre9_arm-user y solicitar únicamente systemimage. Revisar la variante, el tamaño y la estructura del resultado. Los registros de Actions permiten distinguir fallos de descarga, configuración, compilación y auditoría.
5. Si supera los controles, conservar un artefacto comprimido durante un día junto con las revisiones de origen y las sumas SHA-256. Tras descargar y descomprimir el ZIP, ejecutar en la carpeta extraída

```bash
sha256sum -c SHA256SUMS
zstd -t system-laboratorio.img.zst
```

**No flashear.** Esta prueba usa el [producto base de TV](PIE.md). No integra los binarios privados de la placa ni las [HAL experimentales](../boards/r329q-v8.1/pie/README.md). Una imagen parcial carece del arranque y la recuperación verificados. Ningún paso se conecta al deco.

</details>

## Repetir o diagnosticar

Un cambio de hash requiere revisar la descarga oficial antes de actualizar el valor fijado. Ante un error de descarga, revisar primero el proyecto y el estado HTTP. Ante un fallo de compilación, buscar el primer error de Soong, Kati o Ninja y comprobar el espacio restante. El resultado de las pruebas del lanzador y del kernel se informa por separado.
