class Cambio:
 def __init__(self):
  self.pending=None
  self.since=0
 def cancel(self):
  self.pending=None
 def expire(self,t):
  if self.pending and t-self.since>=8:
   self.cancel()
   return True
 def choose(self,current,codigo,t):
  self.expire(t)
  if not current:return 'play'
  if codigo==current:return 'ignore'
  if self.pending!=codigo:
   self.pending=codigo;self.since=t
   return 'ask'
  if t-self.since<1:return 'ignore'
  self.cancel()
  return 'switch'
