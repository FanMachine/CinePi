"""Tiempo de pulsación en segundos. Duraciones de VLC en milisegundos."""
TRAMOS=((.45,5),(1.2,15),(2.3,60),(3.8,180),(5.2,300))
INTERVALO=.32
ESPERA=.33

def paso(segundos):
    return next((n for t,n in reversed(TRAMOS) if segundos>=t),2)

def ajustar(pedido,duracion):
    # Un corto de cinco minutos no debería recorrerse entero en un solo paso.
    tope=300 if duracion>=3600000 else max(2,duracion//20000)
    return max(n for n in (2,5,10,15,30,60,120,180,300) if n<=min(pedido,tope))

def etiqueta(delta):
    n=abs(delta)//1000
    return ('+' if delta>0 else '−')+(f'{n//60} min' if n>=60 and n%60==0 else f'{n} s')
