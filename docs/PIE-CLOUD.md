# Compilar el sistema Pie en GitHub Actions

El [trabajo experimental de system.img](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/pie-cloud.yml) usa un servidor Linux x86-64 estándar de GitHub en un repositorio público. Se puede iniciar con Run workflow después de que el flujo esté en la rama principal. Cada intento parte de cero. No usa una Raspberry, WSL ni un servidor pago del usuario.

El primer [sondeo con Ubuntu 24.04](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50177823443) midió cuatro procesadores virtuales, 15 GiB de RAM visibles, 3 GiB de intercambio y 85 GiB disponibles en el disco raíz. /mnt compartía ese disco. La disponibilidad varía. GitHub [documenta 14 GB para el servidor estándar](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) y [limita cada trabajo a seis horas](https://docs.github.com/en/actions/reference/limits).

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

## Repetir o diagnosticar

Un cambio de hash requiere revisar la descarga oficial antes de actualizar el valor fijado. Ante un error de descarga, revisar primero el proyecto y el estado HTTP. Ante un fallo de compilación, buscar el primer error de Soong, Kati o Ninja y comprobar el espacio restante. El resultado de las pruebas del lanzador y del kernel se informa por separado.
