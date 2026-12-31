"""Generar un paquete independiente a partir de videos propios o patrones de prueba."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from graficos import fichas, pantallas


def demo(origen):
    for nombre, patron in [('P001 Colores', 'testsrc2'), ('P002 Ondas', 'smptebars')]:
        subprocess.run([
            'ffmpeg', '-nostdin', '-loglevel', 'error', '-f', 'lavfi', '-i',
            f'{patron}=size=640x360:rate=25', '-f', 'lavfi', '-i',
            'sine=frequency=440:sample_rate=48000', '-af', 'volume=0.1',
            '-t', '20', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
            '-ac', '2', str(origen / (nombre + '.mp4'))
        ], check=True)


def dimensiones(video):
    raw = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'V:0', '-show_entries',
        'stream=width,height,sample_aspect_ratio,codec_name', '-of', 'json', str(video)
    ])
    streams = json.loads(raw)['streams']
    if not streams or streams[0]['codec_name'] != 'h264':
        raise ValueError(f'{video.name} requiere una pista H.264')
    v = streams[0]
    w, h = v['width'], v['height']
    a, b = map(int, v.get('sample_aspect_ratio', '1:1').split(':'))
    sar = a / b if a and b else 1
    escala = min(1920 / (w * sar), 1080 / h)
    x = round(min(920 / escala / sar, w * .68))
    y = round(min(340 / escala, w * .68 * sar * 272 / 736))
    if not (100 <= x <= 2400 and 40 <= y <= 1200 and w <= 1920 and h <= 1080):
        raise ValueError(f'Dimensiones incompatibles en {video.name}')
    return [x, y, w, h]


def generar(origen, destino):
    biblioteca = destino / 'biblioteca-01'
    videos = biblioteca / 'videos'
    videos.mkdir(parents=True)
    archivos, medidas = {}, {}
    for ruta in sorted(origen.iterdir()):
        ext = ruta.suffix.lower()
        if ext not in ('.mp4', '.mkv'):
            continue
        if ruta.is_symlink() or not ruta.is_file():
            raise ValueError(f'Se necesita un archivo ordinario: {ruta.name}')
        match = re.fullmatch(r'(P[0-9]{3}|S[0-9]{3}-[A-Z][0-9]{2}) (.+)', ruta.stem)
        if not match:
            raise ValueError(f'Usá el formato P001 Título.mp4 o S001-H01 Título.mkv: {ruta.name}')
        codigo, titulo = match.groups()
        titulo = titulo.strip()
        if codigo in archivos or not titulo or not titulo.isprintable() or len(titulo) > 100:
            raise ValueError(f'Código duplicado o título inválido en {ruta.name}')
        copia = videos / (codigo + ext)
        shutil.copyfile(ruta, copia)
        medidas[codigo] = dimensiones(copia)
        archivos[codigo] = dict(titulo=titulo, archivo='videos/' + copia.name,
                                bytes=copia.stat().st_size)
    if not archivos:
        raise ValueError('No hay videos MP4 o MKV')
    catalogo = dict(archivos=archivos, ajustes_db={})
    for ruta, datos in [(biblioteca / 'catalogo.json', catalogo),
                        (destino / 'dimensiones.json', medidas)]:
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf8')
    fichas(destino, archivos)
    pantallas(destino)
    with (biblioteca / 'CONTROL').open('w') as control:
        for ruta in [biblioteca / 'catalogo.json', *sorted(videos.iterdir())]:
            with ruta.open('rb') as f:
                digest = hashlib.file_digest(f, 'sha256').hexdigest()
            print(digest, ruta.relative_to(biblioteca), sep='  ', file=control)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument('--demo', action='store_true')
    modo.add_argument('--videos', type=Path)
    parser.add_argument('--salida', type=Path, default=Path('salida'))
    args = parser.parse_args()
    if args.salida.exists() or args.salida.is_symlink():
        parser.error('La salida ya existe. Elegí otra carpeta con --salida.')
    if args.videos and not args.videos.is_dir():
        parser.error('No encuentro el directorio de videos.')
    with tempfile.TemporaryDirectory(dir=args.salida.parent) as tmp:
        raiz = Path(tmp)
        if args.demo:
            demo(raiz)
        generar(args.videos or raiz, raiz / 'paquete')
        (raiz / 'paquete').rename(args.salida)
    print('Biblioteca, fichas y pantallas listas en', args.salida)


if __name__ == '__main__':
    main()
