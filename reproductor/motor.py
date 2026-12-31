"""Un motor y un reproductor libVLC 3 durante toda la sesión."""
from ctypes import CDLL,c_void_p as ptr,c_int as num,c_char_p as string,POINTER,c_longlong
from os import fsencode, environ
from pathlib import Path
_api=CDLL('libvlc.so.5')
def bind(name,result,*signature):
 f=getattr(_api,'libvlc_'+name)
 f.restype=result
 f.argtypes=signature
 return f
new=bind('new',ptr,num,POINTER(string))
release=bind('release',None,ptr)
create=bind('media_player_new',ptr,ptr)
destroy=bind('media_player_release',None,ptr)
media=bind('media_new_path',ptr,ptr,string)
option=bind('media_add_option',None,ptr,string)
free=bind('media_release',None,ptr)
assign=bind('media_player_set_media',None,ptr,ptr)
play=bind('media_player_play',num,ptr)
stop=bind('media_player_stop',None,ptr)
state=bind('media_player_get_state',num,ptr)
clock=bind('media_player_get_time',c_longlong,ptr)
class Motor:
 def __init__(self,silent=False):
  opts=['--ignore-config','--no-video-title-show','--fullscreen','--no-spu','--audio-track=0','--aout=alsa','--alsa-audio-device=hdmi:CARD=vc4hdmi,DEV=0','--osd','--sub-source=ficha','--no-media-library']
  if Path(environ.get('PULSE_SERVER','').removeprefix('unix:')).is_socket():
   opts.remove('--alsa-audio-device=hdmi:CARD=vc4hdmi,DEV=0')
   opts[opts.index('--aout=alsa')]='--aout=pulse'
   print('Audio continuo')
  else:opts.extend(['--alsa-passthrough=0','--alsa-audio-channels=6'])
  if silent:opts.append('--no-audio')
  argv=(string*len(opts))(*[x.encode() for x in opts])
  self.engine=new(len(opts),argv)
  if not self.engine:raise RuntimeError('libVLC no arrancó')
  self.player=create(self.engine)
  if not self.player:
   release(self.engine)
   raise RuntimeError('No se pudo crear reproductor')
  print('Motor VLC listo')
 def load(self,path,db=0,seconds=0):
  m=media(self.engine,fsencode(path))
  if not m:raise RuntimeError('No se pudo abrir el archivo')
  try:
   if seconds:option(m,f':stop-time={seconds}'.encode())
   if db:
    option(m,b':audio-filter=gain')
    option(m,f':gain-value={10**(db/20):.9f}'.encode())
   assign(self.player,m)
  finally:free(m)
  if play(self.player)!=0:raise RuntimeError('VLC no pudo reproducir')
 def ended(self):return state(self.player) in (5,6,7)
 def stop(self):stop(self.player)
 def close(self):
  if self.player:
   self.stop();destroy(self.player);release(self.engine)
   self.player=self.engine=None
