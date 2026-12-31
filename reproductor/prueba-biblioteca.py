"""Ejecuta exactamente la validación previa a VLC, sin iniciar una película."""
import ast,os,json,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1] if len(sys.argv)>1 else 'equipo.py')
tree=ast.parse(src.read_text())
tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('montaje','path')]
exec(compile(tree,str(src),'exec'))
if len(sys.argv)>2:
 lib=Path(sys.argv[2])
 files=json.loads((lib/'catalogo.json').read_text())['archivos']
 for k in files:
  p=path(k)
  assert p,k
  with p.open('rb') as f:
   assert len(f.read(4096))==4096
   f.seek(-4096,2)
   assert len(f.read(4096))==4096
 print('Aceptados y leídos',len(files),'montaje',montaje(lib))
else:
 with tempfile.TemporaryDirectory() as d:
  lib=Path(d)
  v=lib/'videos'
  v.mkdir()
  files={'P001':dict(archivo='videos/P001.mkv',bytes=2)}
  f=v/'P001.mkv'
  f.write_bytes(b'OK')
  assert path('P001')==f and path('P002') is None
  original=montaje
  montaje=lambda p: 1 if p==lib else 2
  assert path('P001') is None
  montaje=original
  f.write_bytes(b'O')
  assert path('P001') is None
  f.unlink()
  target=lib/'P001.mkv'
  target.write_bytes(b'OK')
  f.symlink_to(target)
  assert path('P001') is None
  files['P001']['archivo']='../P001.mkv'
  assert path('P001') is None
  print('Controles de ruta, montaje, tamaño y enlace OK')
