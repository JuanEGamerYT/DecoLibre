# Colaborar en DecoLibre

Abrí un issue con la revisión de placa y tu resultado. Indicá si surge de una foto, del Android instalado o de una prueba de arranque. Quitá números de serie, códigos QR, direcciones de red, tokens y datos personales.

- Interfaz. Enviá un JSON en profiles/ y comprobalo con tools/check.py. No incluyas apps ni permisos nuevos.
- Placa. Creá un directorio nuevo en boards/ siguiendo el ejemplo. Anotá las diferencias con placas cercanas y el origen y licencia del código. Mantené installer_verified y emmc_boot_verified en false hasta verificar la instalación y el arranque sin tarjeta en una unidad de prueba.
- Sistema. Documentá el kernel, las rutas de montaje y la recuperación. Adjuntá resultados reproducibles de inicio, mando, red, sonido y video. Una imagen para una revisión no se considera universal.

Ejecutá python3 -m unittest discover -s tests antes de abrir el PR. Publicá solo material que tengas derecho a distribuir. No subas copias de eMMC, aplicaciones comerciales, claves de firma o archivos de cuentas.
