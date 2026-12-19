# Cómo colaborar

[Guías](docs/README.md) · [Abrir un issue](https://github.com/JuanEGamerYT/DecoLibre/issues/new/choose)

- **Interfaz.** Compartí el perfil y la resolución. Probá las flechas, OK y Atrás en 720p. Comprobá que el menú se recupere si una app falta y que el perfil persista tras reiniciar. Verificá también la vuelta a Kanji simple.
- **Otra placa.** Creá una ficha en `boards/` con la revisión exacta, los componentes, el origen de los datos y las diferencias con la referencia. Conservá `installer_verified` y `emmc_boot_verified` en falso hasta probar instalación, arranque sin tarjeta y recuperación.
- **Sistema.** Explicá el problema, el cambio y cómo reproducir el resultado. Indicá si probaste en emulador o hardware real. Separá cada cambio de mantenimiento en su propio PR.

Desde la raíz ejecutá `python3 tools/check.py` y `python3 -m unittest discover -s tests`. Indicá la procedencia y la licencia de cada aporte. Excluí fotos con identificadores, direcciones de red, credenciales, códigos QR, archivos privados, volcados de eMMC y aplicaciones comerciales.
