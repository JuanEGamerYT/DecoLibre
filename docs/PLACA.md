# Identificar una placa antes de adaptar Android

[Guías](README.md) · [Ficha de referencia](../boards/r329q-v8.1/README.md)

Buscá la revisión impresa en la placa, el procesador, los chips de RAM y la radio. Muchas cajas comparten carcasa. La etiqueta de Android tampoco basta para identificar el hardware.

Con autorización del dueño, usá ADB desde la red local y aceptá la huella de la computadora en el televisor. Si el sistema no permite depuración por red, no abras puertos por tu cuenta. El inventario requiere Python 3 y una copia del repositorio.

```sh
adb connect IP:PUERTO
adb devices
python3 tools/deco.py IP:PUERTO
adb disconnect IP:PUERTO
```

Reemplazá IP y PUERTO por los del equipo. El inventario compara los archivos accesibles y sus sumas SHA‑256 con la referencia del repositorio. Consultá `local/deco-*/differences.json`. Una coincidencia no garantiza que el cargador, la memoria y el cableado sean compatibles. No publiques los archivos extraídos.

## Prompt para investigar otra revisión

```text
Tengo permiso para examinar mi TV Box en IP:PUERTO. Usá ADB solo para lectura.
Revisá tools/deco.py y compará el inventario con boards/r329q-v8.1.
Separá lo verificado, lo distinto y lo que no se pudo leer. Revisá SoC, RAM,
almacenamiento, cargador, kernel, Wi-Fi, control remoto, video y particiones.
Explicá qué código puede reutilizarse, qué controladores hay que recompilar y
cómo probar la nueva revisión sin escribir en la memoria interna.
No extraigas credenciales ni material DRM. No subas binarios ni datos privados.
Entregá una ficha de placa y un plan de prueba y recuperación.
```
