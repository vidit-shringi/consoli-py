"""Run with python3 test_receiver.py. No physical input device required."""
import sys, tempfile, asyncio
from unittest.mock import MagicMock
from pathlib import Path
from aiohttp import web
from aiohttp.test_utils import TestServer,TestClient
for mod in ('qrcode','evdev','PIL.ImageTk','tkinter','PIL'):
    sys.modules[mod]=MagicMock()
import console as c
async def test():
    c.device=MagicMock()
    app=web.Application()
    app.add_routes([web.get('/play',c.play),web.post('/import',c.upload)])
    with tempfile.TemporaryDirectory() as tmp:
        c.games=Path(tmp)
        async with TestClient(TestServer(app)) as client:
            origin=str(client.make_url('/')).rstrip('/')
            h={'Origin':origin}
            ws=await client.ws_connect('/play',headers=h)
            await ws.send_str('wrong')
            assert (await ws.receive()).type==web.WSMsgType.CLOSE
            ws=await client.ws_connect('/play',headers=h)
            await ws.send_str(c.token)
            assert 'CONNECTED' in (await ws.receive_str())
            await ws.send_str('A|50,-100')
            await asyncio.sleep(.1)
            assert [a.args[2] for a in c.device.write.call_args_list[-2:]]==[16383,-32767]
            await ws.send_str('AU')
            await asyncio.sleep(.1)
            assert any(a.args[1:]==(305,1) for a in c.device.write.call_args_list)
            await asyncio.sleep(.7)
            assert all(a.args[2]==0 for a in c.device.write.call_args_list[-10:])
            await ws.close()
            async def send(name,status):
                r=await client.post('/import',params={'name':name},data=b'sample',headers=h)
                assert r.status==status,(r.status,await r.text())
            await send('test.gba',403)
            h['Authorization']='Bearer '+c.token
            await send('../test.gba',400)
            await send('test.exe',400)
            await send('missing.jpg',400)
            await send('test.gba',200)
            await send('test.gba',409)
            assert (c.games/'test.gba').read_bytes()==b'sample'
    print('Pairing, button down, timeout release, import and rejection tests passed')
c.navigate('','|90,0')
assert c.events.get_nowait()=='right'
c.navigate('|90,0','|93,0')
assert c.events.empty()
c.in_game=True
c.navigate('','A')
assert c.events.empty()
c.in_game=False
asyncio.run(test())
