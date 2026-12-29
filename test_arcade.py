from arcade import Race,Chase
m=Race()
m.key('left');m.key('left')
assert m.lane==0
m.cars[0]=[2,0,2];m.step(.04)
assert m.hit and m.speed==14
for i in range(1000):m.step(.05)
assert m.done=='Second place'
m=Race()
for i in range(1000):
    if i%8==0:m.key('return')
    for d,l,_ in m.cars:
        if 6<d<30 and m.lane==l:m.key('left' if l else 'right')
    m.step(.05)
    if m.done:break
assert m.done=='First place'
for k,gap,n,want in [('right',0,5,'Chase won'),('return',.15,12,'Chase lost'),('right',-.5,3,'Chase lost')]:
    m=Chase()
    for i in range(n):
        m.step(m.duration+gap);m.key(k);m.key(k);m.step(.9)
    assert m.done==want and m.balls==n
m=Chase()
for i in range(3):m.step(2.5);m.step(1)
assert m.out==3 and m.done
print('Race wins, losses, collisions, sixes, double taps, overs and wickets passed')
