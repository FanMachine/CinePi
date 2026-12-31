"""Prueba aislada de la ruta real de CinePi. Sin acceso a vídeo, USB o apagado."""
import ast,time,sys,io
from pathlib import Path
from unittest.mock import Mock
from apagado import Apagado
base=Path(__file__).resolve().parent
arbol=ast.parse((base/'equipo.py').read_text())
arbol.body=[n for n in arbol.body if isinstance(n,ast.FunctionDef) and n.name in ('tick','scan','familiar')]
exec(compile(arbol,'equipo.py','exec'))
clock=time.monotonic
class Time:
 now=10
 def monotonic(self):return self.now
 def sleep(self,t):assert t==3
time=Time()
# Pantallas sintéticas distintas para probar la selección sin distribuir gráficos.
from tempfile import TemporaryDirectory
pantallas = TemporaryDirectory()
base = Path(pantallas.name)
for i, nombre in enumerate(('mando', 'ficha', 'apagar')):
 (base / f'apagar-{nombre}.fb').write_bytes(bytes([i]) * (1920*1080*2))
images=[]
class Pantalla(io.BytesIO):
 def close(self):
  if not self.closed:images.append(self.getvalue())
  super().close()
def open(path,*a,**kw):
 assert path=='/dev/fb0'
 return Pantalla()
familia=Apagado()
current=None
choice=Mock()
choice.expire.return_value=False
motor=Mock()
motor.ended.return_value=False
control=Mock()
control.handle.return_value=None
choice.pending=None
background=Mock()
remote=tv=None
def entradas(*args):
 while eventos:yield eventos.pop(0)
eventos=[]
def pulsar(tecla,src='USB'):
 eventos.append((time.now,tecla,src))
 tick()
def path(k):return None
pulsar('encendido')
assert familia.origen==('USB' if not current else None)
if not current:pulsar('volver')
pulsar('menu')
assert images[-1]==(base/'apagar-mando.fb').read_bytes()
time.now+=2
pulsar('ok','TV')
pulsar('volver')
assert background.call_count==2
for origen in ['mando','ficha']:
 time.now+=2
 if origen=='ficha':scan('C905',time.now)
 else:pulsar('menu')
 assert images[-1]==(base/f'apagar-{origen}.fb').read_bytes()
 time.now+=2
 try:
  if origen=='ficha':scan('C905',time.now)
  else:pulsar('ok')
 except SystemExit as e:assert e.code==42
 else:raise AssertionError()
 assert images[-1]==(base/'apagar-apagar.fb').read_bytes()
files={'P001':{'titulo':'Prueba'}}
current='P001'
scan('C905',time.now)
pulsar('encendido')
assert familia.origen==('USB' if not current else None)
if not current:pulsar('volver')
pulsar('menu')
assert not familia.origen
control.handle.assert_called_once_with('menu',time.now)
print('Integración OK')

pantallas.cleanup()
