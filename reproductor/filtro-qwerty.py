"""Limita el teclado USB del Air Mouse. No lee ni guarda pulsaciones."""
import fcntl,os,struct,sys,re
from pathlib import Path

# HID Usage Page 7, evdev Linux. OK, flechas y Menú del frente.
PERMITIDAS={40:28,79:106,80:105,81:108,82:103,101:127}

def filtrar(nombre,modo):
    if not re.fullmatch(r'event[0-9]+',nombre):raise ValueError('entrada')
    fd=os.open('/dev/input/'+nombre,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        sysdir=Path('/sys/class/input')/nombre
        dev=os.fstat(fd).st_rdev
        if (sysdir/'dev').read_text().strip()!=f'{os.major(dev)}:{os.minor(dev)}':raise ValueError('reconectado')
        if struct.unpack('HHHH',fcntl.ioctl(fd,0x80084502,bytes(8)))[:3]!=(3,0x1915,0x1025):raise ValueError('otro dispositivo')
        if ':1.2/' not in str(sysdir.resolve()) or (sysdir/'device/name').read_text().strip()!='XING WEI 2.4G USB USB Composite Device':raise ValueError('otra interfaz')
        # Los modificadores están duplicados. Cambiar por índice y no solo por código.
        def entrada(i,v=0):
            return struct.pack('BBHI32s',1,0,i,v,b'')
        def obtener(i):
            return struct.unpack_from('II',fcntl.ioctl(fd,0x80284504,entrada(i)),4)
        def asignar(i,v):
            fcntl.ioctl(fd,0x40284504,entrada(i,v))
        antes={}
        for i in range(512):
            try:antes[i]=obtener(i)
            except OSError as e:
                if e.errno==22:break
                raise
        else:raise ValueError('demasiadas entradas')
        permitidas={i:PERMITIDAS[scan-0x70000] for i,(_,scan) in antes.items() if scan-0x70000 in PERMITIDAS}
        if len(permitidas)!=6 or any(antes[i][0]!=v for i,v in permitidas.items()):raise ValueError('mapa inesperado')
        if modo=='ver':
            print('Asignaciones activas:',sum(bool(v) for v,_ in antes.values()),'de',len(antes))
            return
        if modo!='aplicar':raise ValueError('modo')
        cambios=[]
        try:
            for i,(v,scan) in antes.items():
                if v and i not in permitidas:
                    asignar(i,0)
                    cambios.append(i)
            if any(obtener(i)[0]!=permitidas.get(i,0) for i in antes):raise RuntimeError('mapa incompleto')
        except Exception:
            for i in cambios:asignar(i,antes[i][0])
            raise
        print('CinePi QWERTY limitado a 6 controles en',nombre)
    finally:os.close(fd)

if __name__=='__main__':filtrar(sys.argv[1],sys.argv[2])
