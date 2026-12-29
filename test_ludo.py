import asyncio,sys,tempfile,json
from pathlib import Path
from unittest.mock import patch,MagicMock
import ludo
assert len(set(ludo.TRACK))==52
for i in range(4):
    points=[ludo.spot(i,0,d) for d in range(57)]
    assert len(set(points))==57
    assert all(max(abs(x-a),abs(y-b))==1 for (x,y),(a,b) in zip(points,points[1:]))
r=ludo.Room();r.reset()
for i in range(4):r.connect(i,True)
def roll(n):
    with patch.object(ludo.secrets,'randbelow',return_value=n-1):
        assert r.action(r.turn,r.version,'roll')
    r.until=1;r.settle()
roll(3);assert r.turn==1
roll(6);assert r.action(1,r.version,'0') and r.turn==1
r.pieces[0][0]=16
roll(3);assert r.action(1,r.version,'0') and r.pieces[0][0]==-1 and r.turn==1
r.pieces[0][0]=21
roll(5);assert r.action(1,r.version,'0') and r.pieces[0][0]==21 and r.turn==2
r.pieces[2]=[56,56,56,55]
roll(2);assert r.turn==3
r.turn=2;roll(1);assert r.action(2,r.version,'3') and r.winner==2
assert not r.action(2,r.version,'roll')
print('Ludo route, entry, captures, safe stars, exact finish and victory passed')
for mod in ('qrcode','evdev','PIL.ImageTk','tkinter','PIL'):sys.modules[mod]=MagicMock()
import console as c
from aiohttp import web
from aiohttp.test_utils import TestClient,TestServer
async def test():
    c.pads=[MagicMock() for i in range(4)]
    app=web.Application();app.router.add_get('/play',c.play)
    async with TestClient(TestServer(app)) as client:
        async def connect(i):
            ws=await client.ws_connect('/play',headers={'Origin':str(client.make_url('/')).rstrip('/')})
            await ws.send_str(c.token+':client'+str(i))
            return ws
        async def state(ws,predicate):
            for _ in range(20):
                text=await ws.receive_str(timeout=3)
                if text.startswith('~'):
                    s=json.loads(text[1:])
                    if predicate(s):return s
            raise AssertionError()
        peers=[]
        for i in range(4):
            ws=await connect(i);peers.append(ws)
            assert (await ws.receive_str()).startswith('P'+str(i+1))
            await ws.send_str('A')
        await asyncio.sleep(.1)
        assert all(pad.syn.called for pad in c.pads)
        extra=await connect(4)
        assert 'FULL' in await extra.receive_str();await extra.close()
        c.room.reset()
        s=await state(peers[0],lambda s:all(s['online']))
        await peers[1].send_str('~%d:roll'%s['v'])
        await asyncio.sleep(.1)
        assert not c.room.die
        with patch.object(ludo.secrets,'randbelow',return_value=5):
            await peers[0].send_str('~%d:roll'%s['v'])
            await state(peers[0],lambda x:x['rolling'])
        ready=await state(peers[0],lambda x:x['legal'])
        await peers[0].send_str('~%d:0'%ready['v'])
        await state(peers[1],lambda x:x['pieces'][0][0]==0)
        await peers[2].close()
        paused=await state(peers[0],lambda x:not x['online'][2])
        assert not c.room.action(0,paused['v'],'roll')
        peers[2]=await connect(2)
        assert (await peers[2].receive_str()).startswith('P3')
        resume=await state(peers[2],lambda x:all(x['online']))
        assert resume['pieces'][0][0]==0
        assert not c.room.action(0,s['v'],'roll')
        c.room.reset(False)
        await state(peers[0],lambda x:not x['active'])
        for ws in peers:await ws.close()
    print('Four independent sockets, fifth refused, active die, pause and reconnect passed')
asyncio.run(test())
