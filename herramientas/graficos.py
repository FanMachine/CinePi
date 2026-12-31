"""Fichas A4 y fondos originales RGB565 para la edición compartida."""
from array import array
import sys
import subprocess
from io import BytesIO
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw, ImageFont
from reportlab.graphics.barcode.code128 import Code128
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FUENTE = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
TINTA, ORO, PAPEL = '#123344', '#ffc775', '#fff8e6'


def fichas(destino, archivos):
    pdfmetrics.registerFont(TTFont('Cartel', FUENTE))
    pdf = Canvas(str(destino / 'fichas.pdf'), pagesize=A4)
    pdf.setTitle('CinePi · Fichas para recortar')
    grupos = [list((k, d['titulo']) for k, d in archivos.items()),
              [('C901', 'Volver al inicio'), ('C902', 'Pausa'), ('C903', 'Continuar'),
               ('C904', 'Cancelar'), ('C905', 'Apagar · adultos')]]
    for grupo, nombre in zip(grupos, ['Videoteca', 'Controles']):
        for i, (codigo, titulo) in enumerate(grupo):
            if i % 8 == 0:
                if i:
                    pdf.showPage()
                pdf.setFillColor(HexColor(TINTA))
                pdf.setFont('Cartel', 12)
                pdf.drawString(15*mm, 280*mm, 'CinePi   /   ' + nombre)
                pdf.setFont('Cartel', 8)
                pdf.drawRightString(195*mm, 280*mm, 'A4    •    Imprimir al 100 %')
            pdf.saveState()
            pdf.translate((15 + 92*(i % 2))*mm, (213 - 65*((i % 8)//2))*mm)
            pdf.setStrokeColor(HexColor('#98aab0'))
            pdf.rect(0, 0, 88*mm, 62*mm)
            pdf.setFillColor(HexColor(TINTA if codigo != 'C905' else '#853a26'))
            pdf.roundRect(3*mm, 30*mm, 82*mm, 29*mm, 4*mm, fill=1, stroke=0)
            x = 8
            if codigo in archivos:
                video = destino / 'biblioteca-01' / archivos[codigo]['archivo']
                jpg = subprocess.check_output([
                    'ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(video),
                    '-map', '0:V:0', '-frames:v', '1', '-vf',
                    'scale=420:260:force_original_aspect_ratio=increase,crop=420:260,thumbnail=60',
                    '-c:v', 'mjpeg', '-f', 'image2pipe', '-'
                ])
                pdf.drawImage(ImageReader(BytesIO(jpg)), 6*mm, 34*mm, 34*mm, 21*mm)
                x = 43
            pdf.setFillColor(HexColor(ORO))
            pdf.setFont('Cartel', 9)
            pdf.drawString(x*mm, 52*mm, 'CinePi   /   ' + codigo)
            for tam in range(16, 5, -1):
                lineas = ['']
                for letra in titulo:
                    if pdf.stringWidth(lineas[-1]+letra, 'Cartel', tam) > (82-x)*mm:
                        lineas.append('')
                    lineas[-1] += letra
                if len(lineas)*(tam+1) <= 16*mm:
                    break
            if len(lineas) > 6:
                lineas = lineas[:6]
                lineas[-1] = lineas[-1][:-3] + '…'
            pdf.setFillColor(HexColor(PAPEL))
            pdf.setFont('Cartel', tam)
            for n, linea in enumerate(lineas):
                pdf.drawString(x*mm, 49*mm-(n+1)*(tam+1), linea)
            pdf.setFillColor(HexColor('#000000'))
            barra = Code128(codigo, barHeight=16*mm, barWidth=.4*mm, quiet=True)
            barra.drawOn(pdf, (88*mm-barra.width)/2, 8*mm)
            pdf.restoreState()
        pdf.showPage()
    pdf.save()


def pantallas(destino):
    fondo = Image.new('RGB', (1920, 1080), TINTA)
    d = ImageDraw.Draw(fondo)
    d.ellipse((1370, 130, 1610, 370), fill=ORO)
    for y, color in [(760,'#256270'), (885,'#19495b'), (995,'#102a3c')]:
        for x in range(-300, 2100, 460):
            d.ellipse((x, y+(x % 81), x+770, y+670), fill=color)
    mensajes = {
        'pantalla': ('CinePi', 'Pasá una ficha para empezar'),
        'apagar-mando': ('¿Apagamos?', 'Esperá dos segundos y pulsá OK. Atrás cancela.'),
        'apagar-ficha': ('¿Apagamos?', 'Esperá dos segundos y volvé a pasar la ficha.'),
        'apagar-apagar': ('Hasta pronto', 'Apagando el equipo. Todavía no lo desenchufes.'),
    }
    for nombre, (titulo, texto) in mensajes.items():
        imagen = fondo.copy()
        d = ImageDraw.Draw(imagen)
        for y, tam, color, mensaje in [(380, 128, PAPEL, titulo), (565, 49, ORO, texto)]:
            d.text((150,y), mensaje, font=ImageFont.truetype(FUENTE, tam), fill=color)
        if nombre == 'pantalla':
            imagen.resize((960,540)).save(destino/'inicio.png')
        # Solo hay unos cientos de colores, incluidas las letras suavizadas.
        paleta = {}
        for _, (r,g,b) in imagen.getcolors(65536):
            paleta[r,g,b] = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        datos = array('H', map(paleta.__getitem__, imagen.get_flattened_data()
                              if hasattr(imagen, 'get_flattened_data') else imagen.getdata()))
        if sys.byteorder != 'little':
            datos.byteswap()
        (destino / (nombre + '.fb')).write_bytes(datos.tobytes())
