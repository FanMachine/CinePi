from dispositivo import reader,receive,fcntl,Path
from cambio import Cambio
import subprocess as sp,time,sys,os,json,tempfile,signal
base=Path(__file__).resolve().parent
lib=Path('/run/cinepi/media')
catalog=json.loads((lib/'catalogo.json').read_text())
files=catalog['archivos']
current=None
choice=Cambio()
tmp=tempfile.TemporaryDirectory(dir='/run/cinepi')
msg=Path(tmp.name)/'aviso'
dims=json.loads((base/'dimensiones.json').read_text())
os.environ.update(XDG_DATA_HOME=tmp.name,AVISO=str(msg),VLC_PLUGIN_PATH=str(base/'ventana/plugins'))
def montaje(p):
 # OverlayFS puede exponer st_dev distintos en directorios y archivos.
 fd=os.open(p,os.O_PATH|os.O_NOFOLLOW)
 try:
  for line in Path('/proc/self/fdinfo',str(fd)).read_text().splitlines():
   if line.startswith('mnt_id:'):return int(line.split()[1])
  raise OSError('No se pudo verificar el montaje')
 finally:os.close(fd)
def path(k):
 if k not in files:return
 d=files[k]
 p=lib/d['archivo']
 if p.parent!=lib/'videos' or p.stem!=k:return
 try:
  if (not p.parent.is_symlink() and not p.is_symlink() and p.is_file()
      and p.stat().st_size==d['bytes'] and montaje(p)==montaje(lib)):return p
 except OSError as exc:print('Error de lectura',k,exc.errno)
 print('Video rechazado',k)
from motor import Motor
motor=Motor(silent='--silencio' in sys.argv)
from mando import Mando
from controles import Controles
from televisor import Televisor,entradas
remote=Mando()
tv=Televisor()
control=Controles(motor.player,msg)
def black():
 with open('/dev/fb0','wb',buffering=0) as fb:
  fb.write(bytes(1920*1080*2))
def background():
 sp.run(['bash',str(base/'mostrar.sh')],check=True)
def overlay(text=''):
 if not text:
  msg.unlink(missing_ok=True)
  return
 stage=msg.with_suffix('.tmp')
 with stage.open('wb') as out:
  sp.run([base/'ventana/render',os.environ['FICHAS_PIXELS'],str(choice.since+8),text],stdout=out,check=True,timeout=2)
 stage.replace(msg)
def stop():
 global current
 if current is not None:motor.stop()
 current=None;choice.cancel();overlay();control.reset();remote.held.clear();tv.held=None
from apagado import Apagado
familia=Apagado()
def familiar(origen,accion,marca):
 respuesta=familia.recibir(origen,accion,marca,time.monotonic())
 if not respuesta:return
 print('Apagado familiar',respuesta)
 if respuesta=='cancelar':
  background()
  return
 data=(base/('apagar-'+respuesta+'.fb')).read_bytes()
 if len(data)!=1920*1080*2:raise ValueError('Pantalla incompleta')
 with open('/dev/fb0','wb',buffering=0) as fb:
  if fb.write(data)!=len(data):raise OSError('Pantalla incompleta')
 if respuesta=='apagar':
  time.sleep(3)
  sys.exit(42)
def tick():
 if familia.vencer(time.monotonic()):background()
 if current and motor.ended():
  print('Fin',current);stop();background()
 if choice.expire(time.monotonic()):
  overlay();print('Expiró')
 for stamp,cmd,source in entradas(remote,tv):
  if source=="TV":print("Tecla TV",cmd)
  if not current:
   familiar(source,cmd,stamp)
   continue
  if cmd=='encendido':continue
  print('Mando',cmd,current,'ms',round(1000*(time.monotonic()-stamp)))
  if choice.pending:
   if cmd=='volver':
    choice.cancel();overlay()
   elif cmd in ('subir','bajar'):control.handle(cmd,stamp)
   continue
  if control.handle(cmd,stamp)=='salir':
   stop();background()
 if current:control.update(files[current]['titulo'],bool(choice.pending))
def scan(k,stamp=None):
 global current
 tick()
 if not current and (familia.origen or k=='C905'):
  familiar('ficha',k,time.monotonic() if stamp is None else stamp)
  return
 stamp=time.monotonic() if stamp is None else stamp
 if k in ('C901','C902','C903','C904'):
  print('Control',k,current)
  if not current:return
  if k=='C901':
   stop();background()
  else:
   choice.cancel();overlay()
   if k=='C902':
    control.cancel();control.set_pause(True)
   if k=='C903':
    control.cancel();control.set_pause(False)
  return
 p=path(k)
 if not p:return
 action=choice.choose(current,k,stamp)
 print(action,k,stamp,time.monotonic())
 if action=='ask':
  overlay(files[k]['titulo'])
 elif action in ('switch','play'):
  stop()
  if action=='play':black()
  os.environ['FICHAS_PIXELS']='%dx%dx%dx%d'%tuple(dims[k])
  motor.load(p,0,0)
  control.start(catalog['ajustes_db'].get(k[:4],0))
  remote.held.clear();tv.held=None
  current=k
  if action=="play":tv.announce()
def main():
 assert os.listdir('/sys/class/net')==['lo']
 signal.signal(signal.SIGTERM,lambda *_:sys.exit())
 background()
 try:
  while True:
   tick()
   try:
    dev=reader()
    if dev:
     with open(dev,'rb',buffering=0) as f:
      fcntl.ioctl(f,0x400445a0,b"\x01\x00\x00\x00")
      fcntl.ioctl(f,0x40044590,1)
      print('Listo',dev)
      receive(f,scan,tick)
   except (FileNotFoundError,PermissionError):pass
   except OSError as e:
    if e.errno not in (19,16):raise
   time.sleep(.04)
 finally:
  tv.close();remote.close();stop();motor.close()
if __name__=='__main__':main()
