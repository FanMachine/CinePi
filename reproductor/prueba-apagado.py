from apagado import Apagado
for src,key,screen,confirm in [('USB','encendido','mando','ok'),('USB','menu','mando','ok'),('ficha','C905','ficha','C905')]:
 a=Apagado()
 assert not a.recibir('TV','menu',0,0)
 assert not a.recibir(src,key,0,2)
 assert a.recibir(src,key,2,2)==screen
 assert not a.recibir(src,confirm,2.6,2.6)
 assert not a.recibir('TV','ok',4,4)
 assert not a.recibir(src,confirm,3,5)
 assert a.recibir('USB','volver',6,6)=='cancelar'
 assert a.recibir(src,key,7,7)==screen
 assert a.recibir(src,confirm,17,17)=='cancelar'
 assert a.recibir(src,key,20,20)==screen
 assert a.recibir('ficha','P001',22,22)=='cancelar'
 assert a.recibir(src,key,25,25)==screen
 assert a.recibir(src,confirm,27,27)=='apagar'
 assert a.origen is None
print('Confirmación, cancelación, rebotes, TV y vencimiento OK')
