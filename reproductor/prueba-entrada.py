"""Pruebas locales de entrada sin usar dispositivos ni abrir el reproductor."""
from dispositivo import event
import time
from mando import Mando
class Fuente:
 def __init__(self):self.buf=[]
 def press(self,key,v):
  now=time.monotonic()
  self.buf.append(event.pack(int(now),int(1e6*(now%1)),1,key,v))
 def read(self,n):
  data=b''.join(self.buf)
  self.buf.clear()
  return data or None
m=Mando()
m.next_check=time.monotonic()+50
f=Fuente()
m.files={'media':f}
for key,cmd in [(114,'bajar'),(115,'subir')]:
 f.press(key,1)
 for _ in range(50):f.press(key,2)
 assert [c for _,c in m.poll()]==[cmd]
 assert not m.held and not m.poll()
 f.press(key,0)
for role,key in [('teclas',28),('raton',272)]:
 m.files={role:f}
 for i in range(6):
  f.press(key,1);f.press(key,0)
 assert [c for _,c in m.poll()]==['ok']*6
print('OK, volumen y repeticiones comprobados')
