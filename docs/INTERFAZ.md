# Cambiar solo la interfaz

La IA se usa en una computadora o en el teléfono. El deco lee un archivo JSON y no necesita una clave de API. No se ejecutan programas incluidos en el perfil.

## Prompt para copiar

> Editá el perfil de DecoLibre que adjunto. Devolveme únicamente el JSON completo en UTF-8. Mantené la versión 1, los mismos campos y los identificadores de las aplicaciones. Usá un fondo oscuro, foco de alto contraste, tres columnas y títulos cortos. Quiero que se parezca a un Kanji sencillo sin logo, con YouTube primero. Solo modificá el aspecto y el orden de los accesos. No cambies Android ni el firmware. Mi preferencia adicional es ________.

Adjuntá [decolibre.json](../profiles/decolibre.json), [kanji.json](../profiles/kanji.json) o [tv.json](../profiles/tv.json). Para otra estética reemplazá la frase sobre el aspecto.

## Reglas

- name identifica el perfil. title es el encabezado de la primera fila. Usá de 1 a 32 unidades UTF-16 por texto, incluidos los rótulos. Preferí menos de 16 caracteres.
- background y accent llevan colores #RRGGBB. Elegí un fondo oscuro para el texto blanco.
- columns controla el ancho de las portadas de la primera fila y admite 2, 3 o 4. tiles contiene de 1 a 12 objetos con label y package. Se priorizan los accesos instalados de izquierda a derecha.
- El máximo son 16 KiB. No se admiten URLs, scripts como acciones ni campos adicionales. Un acceso solo abre una app instalada cuando lo elegís.
- En una computadora con Python 3 comprobá el resultado con `python3 tools/check.py mi-tv.json`.

## Aplicación y vuelta atrás

1. Guardá el archivo como mi-tv.json. Copialo a un pendrive o al almacenamiento accesible del deco. No hace falta grabar otra imagen.
2. Abrí DecoLibre y elegí **Interfaz → Importar JSON desde archivo**. Seleccioná el archivo y confirmá. Esto requiere un selector de documentos Android. Si falta, siguen disponibles los perfiles incluidos.
3. Usá las flechas y OK. **Aplicaciones** lista apps instaladas. **Ajustes** abre la configuración del dispositivo. La app recuerda el perfil incluso si retirás el pendrive.
4. Para volver, elegí **Interfaz → DecoLibre**. Conservá el archivo externo para importar de nuevo un diseño personalizado.
