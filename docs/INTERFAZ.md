# Personalizar la pantalla de inicio

[Guías](README.md) · [DecoLibre](../profiles/decolibre.json) · [Kanji simple](../profiles/kanji.json) · [TV](../profiles/tv.json)

Si ya tenés DecoLibre, probá los perfiles en **Interfaz**. Para probar el menú en un Android compatible, descargá el artefacto `DecoLibre-debug` de una [compilación correcta](https://github.com/JuanEGamerYT/DecoLibre/actions/workflows/check.yml), descomprimilo e instalá el APK de laboratorio. Abrilo como aplicación y, si te pregunta por el inicio predeterminado, elegí **Solo una vez**.

## Crear un perfil con IA

Adjuntá uno de los JSON de arriba. Cambiá el ejemplo por tus preferencias. La IA se usa fuera del televisor y el perfil solo contiene datos.

```text
Personalizá el perfil adjunto de DecoLibre. Quiero fondo gris oscuro,
foco claro, textos cortos y YouTube primero. Conservá el esquema versión 1,
los nombres de paquete y las aplicaciones existentes. Devolvé el JSON completo
en UTF-8 sin comentarios. Si tenés acceso al proyecto, guardalo como mi-tv.json
y ejecutá python3 tools/check.py mi-tv.json. No modifiques el sistema ni el firmware.
```

El formato admite de 1 a 12 accesos en tiles, de 2 a 4 columnas y colores #RRGGBB. Los textos admiten hasta 32 unidades UTF‑16 y el archivo hasta 16 KiB. Algunos campos dependen de la versión del inicio. Añadir un acceso no instala la aplicación.

## Enviarlo por ADB o pendrive

En una red privada, habilitá la depuración en tu equipo y verificá la huella al conectar. Desde la raíz del proyecto, sustituí IP y PUERTO por los del deco.

```sh
python3 tools/check.py mi-tv.json
adb connect IP:PUERTO
python3 tools/deco.py IP:PUERTO --perfil mi-tv.json
adb disconnect IP:PUERTO
```

El comando verifica la copia en Descargas. También podés copiar el JSON a un pendrive. En la TV abrí **Interfaz → Importar JSON desde archivo**, seleccioná el archivo y confirmá. Si no hay selector de archivos, usá los perfiles incluidos. Desactivá la depuración cuando termines.

Para deshacer el cambio elegí **Interfaz → DecoLibre**. Guardá el JSON si querés reutilizarlo.
