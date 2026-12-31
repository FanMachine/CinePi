"""HDMI-CEC de la Pi. Un solo receptor, sin reenviar teclas al escritorio."""
import fcntl
import os
import struct
import time
from desplazamiento import paso, INTERVALO, TRAMOS

# ABI linux/cec.h, adaptador vc4 del único HDMI de la Pi 3B+.
GET_ADDR, SET_ADDR, RECEIVE, MODE = 0x805c6103, 0xc05c6104, 0xc0386106, 0x40046109
GET_PHYS, TRANSMIT = 0x80026101, 0xc0386105
UI = {0x2b:"ok",0:'ok',1:'avanza',2:'retrocede',3:'izq',4:'der',0x0d:'volver',
      0x35:'menu',0x09:'menu',0x10:'menu',0x11:'menu',0x44:'play',
      0x45:'volver',0x46:'pausa',0x48:'retrocede',0x49:'avanza',
      0x4b:'avanza',0x4c:'retrocede',0x61:'ok',0x64:'volver'}
PLAY = {0x24:'play',0x25:'pausa',0x20:'retrocede',
        5:'avanza',6:'avanza',7:'avanza',9:'retrocede',10:'retrocede',11:'retrocede'}
DECK = {1:'avanza',2:'retrocede',3:'volver'}

def registro():
    # CEC 1.4, una dirección de reproductor, sin emulación de teclado.
    cfg=bytearray(92)
    struct.pack_into('=BBI',cfg,6,5,1,0xffffffff)
    cfg[16:22]=b'CinePi'
    cfg[31],cfg[35],cfg[39]=4,3,16
    return cfg

class Televisor:
    def __init__(self,path='/dev/cec0'):
        self.path=path
        self.fd=None
        self.addr=None
        self.next_check=0
        self.retry=0
        self.held=None
        self.notice=None
        self.active=False
        self.last_tx={}

    def status(self,s):
        if self.notice!=s:
            print('HDMI-CEC',s)
            self.notice=s

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
        self.fd=self.addr=self.held=None
        self.active=False
        self.last_tx.clear()

    def refresh(self,now):
        if self.fd is None:
            self.fd=os.open(self.path,os.O_RDWR|os.O_NONBLOCK)
            # Follower normal. Iniciador y receptor compartidos.
            fcntl.ioctl(self.fd,MODE,struct.pack('=I',0x11))
        cfg=fcntl.ioctl(self.fd,GET_ADDR,bytes(92))
        if not cfg[7] and now>=self.retry:
            self.retry=now+10
            fcntl.ioctl(self.fd,SET_ADDR,registro())
        addr=cfg[0] if cfg[7] and cfg[16:23]==b'CinePi\0' and cfg[0] in (4,8,11) else None
        if self.addr!=addr:
            self.active=False
            self.last_tx.clear()
            self.held=None
        self.addr=addr
        self.status('escucha '+str(addr) if addr else 'sin dirección propia')
        self.next_check=now+1

    def physical(self):
        if self.fd is None or self.addr is None:return None
        try:
            raw=fcntl.ioctl(self.fd,GET_PHYS,bytes(2))
            pa=struct.unpack('=H',raw)[0]
            if pa not in (0,0xffff):return pa.to_bytes(2,'big')
        except OSError as exc:
            print('HDMI-CEC dirección física',exc.errno)
        return None

    def send(self,dest,op,payload):
        # O_NONBLOCK. Los resultados de transmisión no se procesan como teclas.
        if self.fd is None or self.addr is None:return False
        now=time.monotonic()
        if now-self.last_tx.get(op,-10)<.5:return False
        self.last_tx[op]=now
        frame=bytes([(self.addr<<4)|dest,op])+payload
        msg=bytearray(56)
        struct.pack_into('=I',msg,16,len(frame))
        msg[32:32+len(frame)]=frame
        try:
            fcntl.ioctl(self.fd,TRANSMIT,msg)
            print('HDMI-CEC enviado a cola',frame.hex())
            return True
        except OSError as exc:
            print('HDMI-CEC no enviado',op,exc.errno)
            return False

    def announce(self):
        pa=self.physical()
        if pa and self.send(15,0x82,pa):
            self.active=True
            self.send(0,0x8e,b'\x00')

    def routing(self,b):
        if self.addr is None or len(b)<2:return
        header,op=b[:2]
        if header==self.addr:
            if op==0x8f and len(b)==2:
                self.send(0,0x90,b'\x00')
            elif op==0x8d and len(b)==3 and b[2]<=2:
                enabled=b[2]==0 or (b[2]==2 and self.active)
                self.send(0,0x8e,bytes([0 if enabled else 1]))
            return
        if header&15!=15:return
        if op==0x82 and len(b)==4 and header>>4!=self.addr:
            self.active=False
        if header!=15:return
        if op==0x85 and len(b)==2 and self.active:
            pa=self.physical()
            if pa:self.send(15,0x82,pa)
        elif (op==0x86 and len(b)==4) or (op==0x80 and len(b)==6):
            if b[-2:]==self.physical():self.announce()
            else:self.active=False
        elif op==0x36:self.active=False

    def decode(self,b,t):
        # Únicamente mensajes del TV (0) dirigidos a nuestra dirección.
        if self.addr is None or len(b)<2 or b[0]!=self.addr:
            return []
        op=b[1]
        if op==0x45:
            self.held=None
            return []
        if len(b)<3:
            return []
        code=b[2]
        if op==0x41 or op==0x42:
            self.held=None
            cmd=(PLAY if op==0x41 else DECK).get(code)
            return [(t,cmd)] if cmd else []
        if op!=0x44:
            return []
        cmd=UI.get(code)
        if code==0x60 and len(b)>=4:
            cmd=PLAY.get(b[3])
        if not cmd:
            self.held=None
            return []
        # Sólo acelerar cuando el TV sigue enviando pulsaciones. Una tecla
        # sin liberación jamás inicia una repetición por temporizador.
        if self.held and self.held[0]==cmd and 0<=t-self.held[2]<.55:
            _,start,_,due=self.held
            self.held=(cmd,start,t,due)
            if cmd not in ('izq','der') or t<due or t-start>15:
                return []
            self.held=(cmd,start,t,t+INTERVALO)
            return [(t,cmd+':'+str(paso(t-start)))]
        self.held=(cmd,t,t,t+TRAMOS[0][0])
        return [(t,cmd)]

    def poll(self):
        now=time.monotonic()
        commands=[]
        try:
            if now>=self.next_check:
                self.refresh(now)
            if self.fd is None:
                return []
            for _ in range(16):
                try:
                    msg=fcntl.ioctl(self.fd,RECEIVE,bytes(56))
                except BlockingIOError:
                    break
                ns,n=struct.unpack_from('=QI',msg,8)
                t=ns/1e9
                if msg[49]&1 and 2<=n<=16 and -.1<now-t<1:
                    frame=msg[32:32+n]
                    self.routing(frame)
                    commands.extend(self.decode(frame,t))
        except OSError as exc:
            self.close()
            self.next_check=now+5
            self.status('no disponible '+str(exc.errno))
        return commands

def entradas(usb,tv):
    events=[(t,c,'USB') for t,c in usb.poll()]
    events.extend((t,c,'TV') for t,c in tv.poll())
    for t,c,source in sorted(events,key=lambda e:e[0]):
        if source=='TV':
            usb.held.clear()
        else:
            tv.held=None
        yield t,c,source
