"""Ensayo local de la demo, sin dispositivos ni permisos de administrador."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import zxingcpp
from PIL import Image

root = Path(__file__).resolve().parents[1]
player = root / 'reproductor'


def ejecutar(*args, cwd=root):
    subprocess.run(args, cwd=cwd, check=True)


for archivo in sorted(player.glob('prueba-*.py')):
    ejecutar(sys.executable, '-B', archivo, cwd=player)

with TemporaryDirectory() as tmp:
    salida = Path(tmp) / 'demo'
    ejecutar(sys.executable, '-B', 'herramientas/preparar.py', '--demo', '--salida', salida)
    lib = salida / 'biblioteca-01'
    ejecutar('sha256sum', '-c', 'CONTROL', cwd=lib)
    ejecutar(sys.executable, '-B', 'prueba-biblioteca.py', 'equipo.py', lib, cwd=player)
    dims = json.loads((salida/'dimensiones.json').read_text())
    assert set(dims) == {'P001','P002'}
    assert all(len(v) == 4 and v[2:] == [640, 360] for v in dims.values())
    assert sum(f.stat().st_size == 4147200 for f in salida.glob('*.fb')) == 4
    ejecutar('pdftoppm', '-r', '200', '-png', 'fichas.pdf', 'pagina', cwd=salida)
    codigos = []
    for pagina in salida.glob('pagina-*.png'):
        with Image.open(pagina) as imagen:
            codigos.extend(b.text for b in zxingcpp.read_barcodes(imagen))
    assert sorted(codigos) == ['C901','C902','C903','C904','C905','P001','P002'], codigos
    print('Demo verificada. Se leyeron los siete códigos del PDF.')
