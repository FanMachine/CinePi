from cambio import Cambio

c = Cambio()
assert c.choose(None, 'P001', 1) == 'play'
assert c.choose('P001', 'P001', 2) == 'ignore'
assert c.choose('P001', 'P002', 3) == 'ask'
assert c.choose('P001', 'P002', 3.5) == 'ignore'
assert c.choose('P001', 'P002', 4) == 'switch'
assert c.choose('P002', 'P001', 5) == 'ask'
assert c.choose('P002', 'P001', 13) == 'ask'
assert c.choose('P002', 'P003', 14) == 'ask'
c.cancel()
assert c.pending is None
print('Cambio, rebote, vencimiento y cancelación OK')
