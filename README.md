# CinePi

**Una videoteca infantil que se maneja con fichas de papel.** Cada ficha lleva una imagen y un código de barras. El chico elige qué mirar, pasa la ficha por el lector y empieza el video. Cuando termina, vuelve la pantalla de espera. No hay reproducción automática del siguiente título.

![Pantalla de inicio de la edición compartida](docs/inicio.png)

El proyecto nació para que un chico pudiera elegir sus videos sin depender de un teléfono ni de saber leer. La Raspberry Pi guarda la biblioteca en la microSD y puede reproducirla sin internet.

## Probarlo en una computadora

Con Linux, Python 3.11 o posterior, FFmpeg y las fuentes DejaVu podés crear una biblioteca de prueba en unos segundos. Desde la carpeta del proyecto, en Debian o Ubuntu, ejecutá estos comandos.

```bash
sudo apt install python3-venv ffmpeg fonts-dejavu-core
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python herramientas/preparar.py --demo
```

Abrí **salida/fichas.pdf**. La primera hoja tiene las fichas de dos patrones de prueba de 20 segundos con un tono suave. La segunda contiene los controles. Imprimí en A4 al 100 % y guardá la ficha de apagado con los adultos.

![Fichas de la demo con fotogramas y códigos Code 128](docs/fichas.png)

Podés abrir los MP4 de `salida/biblioteca-01/videos/` con VLC. Para reproducirlos al pasar una ficha hace falta [instalar el reproductor en la Raspberry Pi](docs/instalacion.md).

## Armar tu biblioteca

Creá una carpeta con videos propios. El código inicial identifica cada ficha. Conservá ese código para la misma película, aunque le corrijas el título. Asigná uno nuevo a cada video distinto.

```text
mis-videos/
├── P001 La plaza.mp4
├── P002 Día de lluvia.mkv
└── S001-H01 El primer viaje.mp4
```

```bash
.venv/bin/python herramientas/preparar.py --videos mis-videos --salida mi-biblioteca
```

Usá MP4 o MKV con video H.264 de hasta 1920 × 1080, preferentemente con audio AAC estéreo en la primera pista. El programa copia los videos, genera el catálogo y calcula tamaños y sumas de verificación. Necesitás espacio para otra copia. No convierte formatos ni comprueba la reproducción completa. Usa una imagen de los primeros 60 cuadros de cada video para la ficha. La carpeta de salida debe ser nueva. Mantenela fuera del repositorio si contiene material privado.

## Uso en el televisor

| Acción | Qué hacer |
|---|---|
| Empezar | Pasá una ficha de video. |
| Cambiar de título | Pasá la nueva ficha dos veces, dejando entre uno y ocho segundos. |
| Pausar o seguir | Pulsá OK o usá C902 y C903. |
| Buscar una escena | Usá izquierda y derecha, o arriba y abajo para saltos de 30 segundos. OK confirma y Atrás cancela. |
| Volver al inicio | Pulsá Atrás durante la reproducción o pasá C901. C904 cancela un cambio pendiente. |
| Apagar | Desde el inicio pulsá Encendido o Menú en el Air Mouse, esperá dos segundos y confirmá con OK. También podés pasar dos veces C905 con esa pausa. |

La confirmación vence a los diez segundos. El aviso de apagado indica que el proceso empieza. Esperá a que termine antes de quitar la alimentación. Volvé a conectar la alimentación para encender.

## Estado de esta edición

El prototipo funcionó en una Raspberry Pi 3 B+ con lector USB, Air Mouse y 171 videos. En el televisor de destino también respondió el mando de la TV mediante HDMI-CEC. La compatibilidad depende del modelo.

Esta edición trae un fondo nuevo, fichas generadas a partir de tus videos y una adaptación que usa PulseAudio del sistema. No incluye los videos, los afiches ni la tarjeta del prototipo. **Falta probar la instalación completa de esta edición en una Raspberry desde cero.** Consultá [hardware, instalación y recuperación](docs/instalacion.md) y [pruebas y límites](docs/pruebas.md).
