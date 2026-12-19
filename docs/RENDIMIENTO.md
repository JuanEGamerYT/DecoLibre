# Aurora V0.3 · Medir el rendimiento en R329Q_V8.1

[Guías](README.md) · [Pantalla y HDMI](../aurora/README.md)

Primero probá la misma unidad con el perfil de 256 MiB. Después de cada reinicio esperá a que termine la actividad de instalación. Usá la misma resolución y repetí tres veces la misma navegación con cada perfil. Separá los arranques en frío de los reinicios y de las aperturas con la app en memoria. Mantené la protección térmica y el gobernador del kernel.

Con ADB ya autorizado en la red local, reemplazá IP por la dirección de la placa. Durante la medición, navegá por la app indicada sin cerrarla ni cambiar de proceso.

```sh
python3 tools/tv_performance.py IP inicio --seconds 30
python3 tools/tv_performance.py IP youtube --seconds 30
python3 tools/tv_performance.py IP netflix --seconds 30
```

La herramienta solo lee contadores. No inicia aplicaciones ni cambia la depuración. Un valor null significa que el dato no estuvo disponible o el contador retrocedió. Los campos de CPU reflejan todo Android y excluyen la espera de E/S del tiempo ocupado. Compará las páginas intercambiadas, los fallos mayores y la RAM disponible con los cuadros tardíos. La espera de E/S y los fallos mayores no identifican por sí solos el dispositivo de almacenamiento responsable.

El renderizador corresponde a SurfaceFlinger. Comprobá también EGL en MediaLab y la estabilidad tras tres arranques y reproducción continuada. Los cuadros de gfxinfo son de interfaz. Para marcar un servicio de streaming como operativo hacen falta imagen en movimiento y audio sincronizado en el reproductor real.

## Criterios para la primera versión

- Registrar arranque, fluidez, temperatura, audio, HDMI, mando, suspensión, red, selección de memoria y recuperación en la placa de referencia.
- Verificar aceleración gráfica y decodificación de video por separado. Documentar cada limitación de las aplicaciones protegidas.
- Mantener separadas la imagen de prueba por tarjeta y la instalación interna. Para ofrecer esta última hay que verificar restauración y arranque sin tarjeta.
- Para ampliar la compatibilidad, registrar por revisión el SoC, RAM, almacenamiento, cargador, árbol de dispositivos, alimentación, red, video, audio y mando. Mantener el sistema y el inicio comunes cuando el ABI lo permita. Validar en cada placa el núcleo, sus controladores y la capa de hardware. Una revisión desconocida queda sin soporte hasta tener evidencia física.
