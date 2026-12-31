"""Confirmación en Rivendel. No acepta OK del televisor ni eventos acumulados."""
class Apagado:
    def __init__(self):
        self.origen=None
        self.inicio=0

    def vencer(self,ahora):
        if self.origen and ahora-self.inicio>=10:
            self.origen=None
            return True
        return False

    def recibir(self,origen,accion,marca,ahora):
        if not -.1 <= ahora-marca < 1:
            return None
        if self.vencer(ahora):
            return 'cancelar'
        if origen=='TV':
            return None
        if self.origen:
            if (origen,accion) in [('USB','volver'),('ficha','C904')]:
                self.origen=None
                return 'cancelar'
            if origen=='ficha' and accion!='C905':
                self.origen=None
                return 'cancelar'
            if origen==self.origen and accion==('ok' if origen=='USB' else 'C905'):
                if marca-self.inicio>=1:
                    self.origen=None
                    return 'apagar'
            return None
        if (origen,accion) in [('USB','encendido'),('USB','menu'),('ficha','C905')]:
            self.origen=origen
            self.inicio=ahora
            return 'mando' if origen=='USB' else 'ficha'
