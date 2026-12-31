"""Air Mouse XING WEI. Solo eventos del receptor y nunca texto hacia el lector."""
import fcntl, os, time, struct, ctypes
from pathlib import Path
from dispositivo import event
from desplazamiento import paso,INTERVALO,TRAMOS

# Identificadores comprobados en el receptor. No se reenvía el teclado.
ACTIONS={('sistema',116):'encendido',('teclas',28):'ok',('raton',272):'ok',
         ('media',158):'volver',('raton',273):'volver',
         ('teclas',105):'izq',('teclas',106):'der',
         ('teclas',103):'avanza',('teclas',108):'retrocede',
         ('teclas',127):'menu',('media',115):'subir',('media',114):'bajar'}

NAME='XING WEI 2.4G USB USB Composite Device'
ROLES={NAME:'teclas',NAME+' Mouse':'raton',NAME+' Consumer Control':'media',
       NAME+' System Control':'sistema'}

def interfaces():
    devices={}
    parents=set()
    for entry in Path('/sys/class/input').glob('event*'):
        p=entry/'device'
        if [(p/'id'/key).read_text().strip() for key in ('bustype','vendor','product')]!=['0003','1915','1025']:
            continue
        usb=next((a for a in entry.resolve().parents if (a/'bInterfaceNumber').exists()),None)
        if usb is None:return {}
        parents.add(usb.parent)
        name=(p/'name').read_text().strip()
        interface=(usb/'bInterfaceNumber').read_text().strip()
        role=ROLES.get(name)
        if name==NAME and interface=='03':role='extra'
        if not role or interface!=('02' if role=='teclas' else '03') or role in devices:return {}
        devices[role]='/dev/input/'+entry.name
    return devices if len(parents)==1 and len(devices)==5 else {}

class Mando:
    def __init__(self):
        self.files={}
        self.next_check=0
        self.held={}
    def close(self):
        for f in self.files.values():f.close()
        self.files.clear()
        self.held.clear()
    def refresh(self):
        devices=interfaces()
        if devices=={role:f.name for role,f in self.files.items()}:return
        self.close()
        for role,path in devices.items():
            f=open(path,'rb',buffering=0)
            self.files[role]=f
            os.set_blocking(f.fileno(),False)
            fcntl.ioctl(f,0x400445a0,(1).to_bytes(4,'little'))
            fcntl.ioctl(f,0x40044590,1)
            if role=='raton':
                # EVIOCSMASK local al descriptor, descartar REL_X, REL_Y y rueda.
                mask=ctypes.c_uint32(0)
                try:fcntl.ioctl(f,0x40104593,struct.pack('=IIQ',2,4,ctypes.addressof(mask)))
                except OSError:print('Sin máscara de movimiento')
        if self.files:print('Mando listo')
    def poll(self):
        now=time.monotonic()
        commands=[]
        try:
            if now>=self.next_check:
                self.next_check=now+1
                self.refresh()
            for role,f in self.files.items():
                data=f.read(event.size*128)
                if data is None:continue
                if not data:raise OSError('desconectado')
                for sec,us,typ,key,value in event.iter_unpack(data):
                    if typ==0 and key==3:
                        self.held.clear()
                        print('Eventos perdidos',role)
                        break
                    if typ!=1:continue
                    stamp=sec+us*1e-6
                    cmd=ACTIONS.get((role,key))
                    if cmd is None:continue
                    if value==0:
                        self.held.pop(cmd,None)
                    elif value==1 and -.1<now-stamp<1:
                        # EV_KEY 1 es una pulsación. No repetir volumen ni OK.
                        if cmd in ('izq','der'):
                            self.held.clear()
                            self.held[cmd]=(stamp,stamp+TRAMOS[0][0],role,key)
                        else:self.held.clear()
                        commands.append((stamp,cmd))
            for cmd,(start,due,role,key) in list(self.held.items()):
                if now<due:continue
                keys=bytearray(96)
                fcntl.ioctl(self.files[role],0x80604518,keys)
                if now-start>15 or not (keys[key//8] & (1<<(key%8))):
                    self.held.pop(cmd)
                    continue
                self.held[cmd]=(start,now+INTERVALO,role,key)
                commands.append((now,cmd+':'+str(paso(now-start))))
        except OSError as exc:
            self.close()
            self.next_check=now+.25
            print('Revisar mando',exc.errno)
            return []
        return sorted(commands)
