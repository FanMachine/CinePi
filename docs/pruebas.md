# Pruebas reproducibles

Desde la raíz del proyecto, con el entorno Python del README y sin privilegios, ejecutá lo siguiente en Linux.

```bash
sudo apt install poppler-utils
.venv/bin/pip install zxing-cpp
.venv/bin/python -B herramientas/verificar.py
```

El ensayo ejecuta seis pruebas aisladas de apagado, validación de archivos, cambio de ficha, entrada USB, confirmación familiar y HDMI-CEC. Genera dos videos temporales, verifica sus sumas y dimensiones, comprueba el tamaño de cuatro pantallas y decodifica los siete códigos desde el PDF rasterizado. Los mensajes «Video rechazado» son esperables en las pruebas con archivos inválidos. El apagado se simula.

Para probar la compilación usá el paso 2 de la [guía de instalación](instalacion.md). La verificación de la demo no carga el motor de reproducción ni accede a los dispositivos. Los ensayos de software se realizaron en Linux x86_64, con VLC 3. En el equipo real comprobá lo siguiente.

- El lector solo acepta una ficha al recibir Enter. Si no aparece «Listo», revisá el identificador USB, el sufijo y los permisos del grupo input.
- Si falla la pantalla inicial, cotejá tty1, tamaño, profundidad y stride con mostrar.sh. Si faltan controles en pantalla, repetí la compilación en la Pi y verificá que VLC liste ficha.
- Para problemas de sonido, revisá aplay -l, el nombre de la tarjeta en audio.sh y motor.py y el registro de cinepi-audio. Esta variante usa el ejecutable instalado por el sistema, a diferencia de la copia privada de PulseAudio del prototipo.
- Comprobá pausa, reanudación, volumen, búsqueda, doble lectura, fin de película y apagado completo. Probá fichas en papel y una película larga. El control del televisor depende de la implementación de HDMI-CEC.
