from unittest.mock import patch
import struct
from televisor import Televisor,GET_PHYS,TRANSMIT
tv=Televisor()
tv.announce()
tv.fd=42
tv.addr=4
sent=[]
def io(fd,op,arg):
 if op==GET_PHYS:return struct.pack('=H',0x2300)
 assert op==TRANSMIT and len(arg)==56
 n=struct.unpack_from('=I',arg,16)[0]
 sent.append(arg[32:32+n].hex())
def route(hexstr):
 tv.last_tx.clear()
 tv.routing(bytes.fromhex(hexstr))
with patch('televisor.fcntl.ioctl',side_effect=io):
 route('0f85')
 route('0f862000')
 route('1f862300')
 assert not sent
 tv.announce()
 tv.announce()
 assert sent==['4f822300','408e00']
 route('0f85')
 assert sent.pop()=='4f822300'
 route('8f822000')
 route('0f85')
 assert len(sent)==2 and not tv.active
 route('0f862300')
 assert sent[2:]==sent[:2]
 route('048d02')
 route('048d01')
 route('048f')
 assert sent[-3:]==['408e00','408e01','409000']
 assert tv.decode(bytes.fromhex('04442b'),2)==[(2,'ok')]
with patch('televisor.fcntl.ioctl',side_effect=OSError(16,'busy')):
 tv.announce()
assert tv.decode(bytes.fromhex('044403'),3)==[(3,'izq')]
print('Fuente, selección HDMI, consultas, ENTER y errores OK')
