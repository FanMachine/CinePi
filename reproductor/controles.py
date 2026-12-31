"""Controles de sesión. Solo el lector puede iniciar la reproducción."""
import time,struct
from desplazamiento import ajustar,etiqueta,ESPERA
from motor import bind,ptr,num,c_longlong,state,clock
duration=bind('media_player_get_length',c_longlong,ptr)
seek=bind('media_player_set_time',None,ptr,c_longlong)
pause=bind('media_player_set_pause',None,ptr,num)
volume=bind('audio_set_volume',num,ptr,num)
level=bind('audio_get_volume',num,ptr)

class Controles:
 def __init__(self,player,msg):
  self.player=player
  self.msg=msg
  self.vol=80
  self.reset()
 def reset(self):
  self.target=None
  self.mode=''
  self.until=0
  self.last=None
  self.db=0
  self.applied=False
  self.jump_at=0
  self.jump_due=None
  self.jump_sent=0
  self.indicador=""
  self.pause_request=None
  self.check_volume=0
  self.paused=False
 def apply(self):
  value=round(self.vol*10**(min(0,self.db)/60))
  self.applied=volume(self.player,value)==0
  self.check_volume=time.monotonic()+.15
  if self.applied:print('Volumen',self.vol,'VLC',value)
 def start(self,db):
  self.reset()
  self.db=db
  self.apply()
 def show(self,mode,seconds):
  self.mode=mode
  self.until=time.monotonic()+seconds
  self.last=None
 def cancel(self):
  self.target=None
  self.show('',0)
 def set_pause(self,on):
  self.paused=on
  self.pause_request=on
  self.pause_retry=time.monotonic()+.35
  self.pause_left=2
  pause(self.player,int(on))
  self.show('Pausa' if on else 'Reproduciendo',2)
 def handle(self,cmd,now):
  if cmd in ('subir','bajar'):
   self.vol=max(0,min(100,self.vol+(5 if cmd=='subir' else -5)))
   self.apply()
   self.show('Volumen',1.8)
   return
  if cmd=='volver' and self.target is None:return 'salir'
  if cmd in ('play','pausa'):
   if self.target is not None:
    if cmd=='play':seek(self.player,self.target)
    self.cancel()
   self.set_pause(cmd=='pausa')
   return
  if cmd=='ok' and self.target is None:
   self.set_pause(not self.paused)
   return
  cmd,_,step=cmd.partition(':')
  if state(self.player) not in (3,4) and cmd not in ('ok','volver','avanza','retrocede','izq','der'):return
  end=duration(self.player)
  cur=max(0,clock(self.player))
  if cmd=='volver':
   if self.target is None:return 'salir'
   self.cancel()
   pause(self.player,int(self.paused))
   self.show('Pausa' if self.paused else 'Reproduciendo',1.5)
  elif cmd=='ok':
   if self.target is not None:
    seek(self.player,self.target)
    self.cancel()
    self.set_pause(False)

  elif cmd=='menu':
   if self.target is None:
    if self.mode=='Información' and self.until>now:self.show('',0)
    else:self.show('Información',5)
  elif end>0 and cmd in ('izq','der','avanza','retrocede'):
   limit=max(0,end-1000)
   recent=self.jump_due is not None or (self.jump_sent and now-self.jump_sent<.55)
   origin=self.jump_pos if recent else cur
   if cmd in ('izq','der'):
    if self.target is None:
     self.pause_request=None
     self.origen_busqueda=cur//1000
     self.target=origin
     self.jump_due=None
     self.jump_at=self.jump_sent=0
     pause(self.player,1)
    diff=ajustar(int(step or 2),end)*(1000 if cmd=='der' else -1000)
   else:
    diff=30000 if cmd=='avanza' else -30000
   if self.target is not None:
    self.target=max(0,min(limit,self.target+diff))
    self.indicador=etiqueta(diff)
    self.show('',0)
   else:
    if self.jump_due is None:self.jump_base=origin
    self.jump_pos=max(0,min(limit,origin+diff))
    self.jump_at=now
    self.jump_due=now+ESPERA
    delta=self.jump_pos-self.jump_base
    self.show(etiqueta(delta) if abs(delta)>=1000 else 'Sin cambio',2)
 def update(self,title,pending):
  now=time.monotonic()
  if self.pause_request is not None:
   actual=state(self.player)
   if actual==3+int(self.pause_request):
    self.pause_request=None
   elif actual in (3,4) and now>=self.pause_retry:
    # Dar tiempo a VLC para procesar el salto previo sin llenar la cola.
    if self.pause_left:
     self.pause_left-=1
     self.pause_retry=now+.7
     pause(self.player,int(self.pause_request))
    else:
     print('Pausa sin confirmar',self.pause_request,actual)
     self.pause_request=None
     self.paused=actual==4
     self.show('Pausa' if self.paused else 'Reproduciendo',1.5)
  if self.jump_due and now>=self.jump_due:
   self.jump_due=None
   if self.jump_pos!=self.jump_base:
    seek(self.player,self.jump_pos)
    self.jump_sent=now
    print('Salto a',self.jump_pos//1000,'s')
  if now>=self.check_volume:
   self.check_volume=now+1
   if not self.applied or level(self.player)!=round(self.vol*10**(min(0,self.db)/60)):self.apply()
  if pending:
   self.last=None
   return
  mode=self.mode if now<self.until else ''
  if self.target is not None and mode!='Volumen':mode=self.indicador+'   ·   OK confirma   ·   Atrás cancela'
  elif not mode and state(self.player)==4:mode='Pausa'
  if not mode:
   if self.last is not None or self.msg.exists():self.msg.unlink(missing_ok=True)
   self.last=None
   return
  end=max(0,duration(self.player)//1000)
  pos=self.target if self.target is not None else clock(self.player)
  if self.target is None and (self.jump_due or (self.jump_sent and now-self.jump_sent<.35)):pos=self.jump_pos
  sec=max(0,min(end,pos//1000))
  key=mode,sec,end,self.vol
  if self.last==key:return
  self.last=key
  stage=self.msg.with_suffix('.tmp')
  origin=self.origen_busqueda if self.target is not None else -1
  stage.write_bytes(struct.pack('=d',-(now+86400))+f'{sec} {end} {self.vol}\n{mode}\n{title}\n{origin}\n'.encode())
  stage.replace(self.msg)
