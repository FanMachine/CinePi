# Instalar CinePi en una Raspberry Pi dedicada

Esta guía es para una tarjeta nueva de pruebas. Conservá una copia de cualquier tarjeta en uso. Los comandos instalan servicios y reglas USB, y en el último paso reservan la consola local para CinePi. Mantené un acceso de mantenimiento independiente por SSH hasta verificar que todo funciona.

## 1. Comprobar el equipo

- Raspberry Pi 3 B+ con alimentación estable y Raspberry Pi OS Lite Trixie de 32 bits, sin escritorio ni inicio automático de sesión. Usá un usuario de administración con sudo y otro usuario llamado `videoteca`, o usá `videoteca` como usuario inicial. La guía supone que existe el grupo `videoteca`.
- microSD con espacio para el sistema y los videos, cable HDMI y televisor encendido en la entrada correcta antes de arrancar.
- Lector USB HID configurado para Code 128 y sufijo Enter. El código busca exactamente un lector `0581:011a` en la interfaz 0. Para otro lector revisá `reproductor/dispositivo.py` antes de instalar.
- Air Mouse XING WEI `1915:1025`. El módulo `mando.py` comprueba también nombres e interfaces. Las reglas incluidas afectan solo al receptor indicado. HDMI-CEC es opcional.

Desde SSH en la Pi, comprobá el entorno. Los nombres y valores de referencia están debajo.

```bash
id videoteca
getent group videoteca
dpkg --print-architecture
cat /sys/class/graphics/fb0/{virtual_size,bits_per_pixel,stride}
cat /sys/class/tty/tty0/active
lsusb
aplay -l
```

Se espera armhf, 1920,1080, 16 bits RGB565, 3840 bytes por línea y tty1 activa. La salida de audio prevista es `hdmi:CARD=vc4hdmi,DEV=0`. Instalá usbutils y alsa-utils si faltan lsusb o aplay. Si difieren los valores de pantalla, resolvé el modo de video antes de activar el servicio. El programa comprueba estos valores al dibujar.

## 2. Preparar archivos y compilar

Copiá el proyecto y la salida generada según el [README](../README.md) a la Pi. Ejecutá lo siguiente desde la raíz del proyecto, como usuario normal. Compilá en la Pi, aunque hayas generado la biblioteca en otra computadora.

```bash
sudo apt update
sudo apt install gcc libc6-dev libcairo2-dev libvlccore-dev libvlc5 vlc-bin vlc-plugin-base pulseaudio fonts-urw-base35 fonts-dejavu-core alsa-utils usbutils
sh reproductor/ventana/compilar.sh
paquete=salida
(cd "$paquete/biblioteca-01" && sha256sum -c CONTROL)
python3 -B reproductor/prueba-biblioteca.py reproductor/equipo.py "$paquete/biblioteca-01"
```

La compilación debe listar el complemento `ficha` de VLC 3. Cambiá `paquete=salida` si elegiste otro nombre. Para evitar duplicar videos en la tarjeta, podés preparar el paquete en un disco externo. La prueba de biblioteca verifica rutas, tamaños y lectura de los extremos de cada archivo.

## 3. Copiar en una instalación nueva

Comprobá que las rutas de destino todavía no existan. Si una ya existe, detenete y respaldá esa instalación. Ejecutá el bloque en Bash desde la misma carpeta.

```bash
(
set -eu
for ruta in /opt/cinepi /opt/cinepi-audio /home/videoteca/biblioteca-01 /etc/systemd/system/cinepi.service; do
    if sudo test -e "$ruta"; then echo "Ya existe $ruta"; exit 1; fi
done
sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin cinepi
sudo install -d /opt/cinepi/ventana/plugins /opt/cinepi-audio
sudo install -m644 reproductor/*.py reproductor/mostrar.sh "$paquete"/*.fb "$paquete/dimensiones.json" /opt/cinepi/
sudo install -m644 reproductor/ventana/fuentes.conf /opt/cinepi/ventana/
sudo install -m755 reproductor/ventana/render /opt/cinepi/ventana/
sudo install -m644 reproductor/ventana/plugins/libficha_plugin.so /opt/cinepi/ventana/plugins/
sudo install -m755 configuracion/audio.sh /opt/cinepi-audio/
lib=/home/videoteca/biblioteca-01
sudo cp -R "$paquete/biblioteca-01" "$lib"
sudo chown -R videoteca:videoteca "$lib"
sudo chmod 750 "$lib" "$lib/videos"
sudo chmod 640 "$lib"/{CONTROL,catalogo.json} "$lib"/videos/*
sudo install -m644 configuracion/*.service /etc/systemd/system/
sudo install -d /etc/systemd/system/cinepi.service.d
sudo install -m644 configuracion/{apagado,audio,pantalla,ribera}.conf /etc/systemd/system/cinepi.service.d/
sudo install -m644 configuracion/*.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo systemctl daemon-reload
sudo systemd-analyze verify cinepi.service cinepi-acceso.service cinepi-audio.service
)
```

Si falló un paso, revisá el error antes de seguir. No copies todos los archivos .conf juntos. La configuración de consola y la de montaje tienen otros destinos. La regla de teclado limita el QWERTY trasero del Air Mouse. Desconectá y volvé a conectar el receptor para aplicarla.

## 4. Ensayo y arranque automático

Conectate por SSH y comprobá que no haya una sesión de usuario abierta en tty1. El siguiente bloque detiene la consola de inicio de sesión de esa terminal hasta que la restaures o reinicies.

```bash
sudo systemctl stop getty@tty1.service
sudo systemctl start cinepi.service
systemctl status cinepi.service cinepi-acceso.service cinepi-audio.service --no-pager
sudo journalctl -b -u cinepi -u cinepi-acceso -u cinepi-audio -n 60
```

La comprobación de integridad lee todos los videos y puede demorar en bibliotecas grandes. Verificá que aparezcan el fondo, el mensaje «Listo» del lector y «Audio continuo». Probá ambas fichas, sonido, pausa, cambio y vuelta al inicio. Solo después configurá el arranque.

```bash
sudo install -D -m644 configuracion/90-cinepi.conf /etc/systemd/system/getty@tty1.service.d/90-cinepi.conf
sudo systemctl daemon-reload
sudo systemctl enable cinepi.service
```

Probá apagar con el mando desde el inicio. Tras el apagado completo, reconectá la alimentación y probá otra ficha. Verificá también un arranque sin red antes de darlo por terminado.

## Recuperación y mantenimiento

Para recuperar la consola desde SSH, usá estos comandos. La biblioteca queda en su lugar.

```bash
sudo systemctl disable --now cinepi.service
sudo systemctl stop cinepi-audio.service cinepi-acceso.service
sudo rm -f /etc/systemd/system/getty@tty1.service.d/90-cinepi.conf
sudo systemctl daemon-reload
sudo systemctl start getty@tty1.service
```

Si no hay SSH, con la tarjeta apagada montá la partición raíz en otra computadora Linux y apartá el archivo 90-cinepi.conf y el enlace multi-user.target.wants/cinepi.service de su directorio systemd. Para deshacer el filtro del mando retirale a la Pi las dos reglas 99-cinepi de /etc/udev/rules.d, recargá las reglas y reconectá el receptor.

Al cambiar la biblioteca, detené CinePi y cinepi-acceso, respaldá la anterior y sustituí juntos biblioteca-01 y dimensiones.json. Verificá permisos y CONTROL de nuevo antes de iniciar.

El prototipo también usa la capa temporal en RAM de Raspberry Pi OS. Es opcional. Activala con raspi-config solo después de probar una copia de la tarjeta y terminar los cambios persistentes. El archivo cinepi-remount.conf se conserva como referencia para un fallo concreto de systemd-remount-fs con OverlayFS en el prototipo. No se instala en esta guía. Antes de entregar el equipo revisá los accesos de mantenimiento y deshabilitá los que ya no hagan falta.
