import struct,fcntl,time,select,json,sys
from pathlib import Path
event=struct.Struct('llHHi')
keys={**dict(zip(range(2,12),'1234567890')),**dict(zip(range(16,26),'QWERTYUIOP')),**dict(zip(range(30,39),'ASDFGHJKL')),**dict(zip(range(44,51),'ZXCVBNM')),12:'-',53:'/',74:'-',98:'/'}
def reader():
    devices=[]
    for d in Path('/sys/class/input').glob('event*'):
        info=d/'device/id'
        if [(info/k).read_text().strip() for k in ('bustype','vendor','product')]==['0003','0581','011a'] and ':1.0/' in str(d.resolve()):
            devices.append('/dev/input/'+d.name)
    return devices[0] if len(devices)==1 else None
def receive(f,scan,tick):
    buf='';last=0
    while True:
        tick()
        if not select.select([f],[],[],.015)[0]:continue
        raw=f.read(event.size)
        if not raw:return
        sec,usec,t,c,v=event.unpack(raw)
        if t!=1 or v!=1 or c in (42,54,58):continue
        now=sec+usec/1e6
        if now-last>1:buf=''
        last=now
        if c in (28,96):
            scan(buf.replace('/','-'),now);buf=''
        else:buf=(buf+keys.get(c,'?'))[:20]
