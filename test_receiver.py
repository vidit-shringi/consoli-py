"""Run with python3 test_receiver.py. No physical input device required."""
import sys, tempfile, asyncio
from unittest.mock import MagicMock
from pathlib import Path
from aiohttp import web
from aiohttp.test_utils import TestServer,TestClient
for mod in ('qrcode','evdev','PIL.ImageTk','tkinter','PIL'):
    sys.modules[mod]=MagicMock()
import console as c
import catalog,io,zipfile
from unittest.mock import patch
async def test():
    c.device=MagicMock()
    app=web.Application()
    app.add_routes([web.get('/play',c.play),web.post('/import',c.upload),web.post('/catalog',c.store),web.post('/catalog/{key}',c.store)])
    with tempfile.TemporaryDirectory() as tmp:
        c.games=Path(tmp)
        c.boost.ROOT=Path(tmp)/"test-settings"
        async with TestClient(TestServer(app)) as client:
            origin=str(client.make_url('/')).rstrip('/')
            h={'Origin':origin}
            ws=await client.ws_connect('/play',headers=h)
            await ws.send_str('wrong')
            assert (await ws.receive()).type==web.WSMsgType.CLOSE
            c.mouse=MagicMock()
            headers=dict(h,Authorization='Bearer '+c.token)
            assert (await client.post('/catalog',headers=headers)).status==403
            ws=await client.ws_connect('/play',headers=h)
            await ws.send_str(c.token)
            assert 'CONNECTED' in (await ws.receive_str())
            assert await ws.receive_str()=='TOUCHPAD'
            await ws.send_str('#["mode","Enhanced HD"]')
            assert "Enhanced HD" in await ws.receive_str()
            await ws.send_str('#["speed",77]')
            assert await ws.receive_str()=="#error"
            await ws.send_str("FA")
            await asyncio.sleep(.1)
            assert any(a.args[1:]==(313,1) for a in c.device.write.call_args_list)
            await asyncio.sleep(.7)
            assert [a.args[2] for a in c.device.write.call_args_list if a.args[1]==313][-1]==0
            await ws.send_str('@left')
            await ws.send_str('@5,2,0')
            await asyncio.sleep(.1)
            assert [a.args[2] for a in c.mouse.write.call_args_list]==[1,0,5,2]
            assert (await client.post('/catalog',headers=h)).status==403
            assert (await client.post('/catalog/unknown',headers=headers)).status==404
            rows=await (await client.post('/catalog',headers=headers)).json()
            assert len(rows)==18 and sum(r['system']=='GBA' for r in rows)==10
            for k in catalog.EXTRA:
                assert catalog.source(k).startswith(catalog.HUB) and catalog.source(k).endswith('.gba')
            c.in_game=True
            c.keyboard=MagicMock()
            for app in ['retroarch','flatpak','moonlight-qt']:
                c.active_process=MagicMock(args=[app])
                c.active_process.poll.side_effect=[None,0]
                await ws.send_str('!home')
                assert (await ws.receive_str()).startswith('!STREAM' if app=='moonlight-qt' else '!HOME')
            assert [x.args[2] for x in c.device.write.call_args_list if x.args[1]==c.ec.BTN_MODE]==[1,0]
            assert [x.args[2] for x in c.keyboard.write.call_args_list]==[1,1,0,0,1,1,1,1,0,0,0,0]
            c.in_game=False;c.active_process=None
            print('Paired Home, PSP shortcut and Moonlight disconnect passed')
            with patch.object(catalog,'fetch',return_value=b'NES\x1a'+bytes(16396)):
                resp=await client.post('/catalog/nova',headers=headers)
                assert 'Installed' in await resp.text()
                assert catalog.installed(c.games,'nova')
                assert catalog.install(c.games,'nova')=='Already installed'
            with patch.object(catalog,'fetch',return_value=b'<html>oops'):
                assert 'Invalid' in catalog.install(c.games,'bob')
            archive=io.BytesIO()
            gb=bytearray(32768)
            gb[0x104:0x108]=bytes.fromhex('ceed6666')
            gb[0x14d]=231
            with zipfile.ZipFile(archive,'w') as z:z.writestr('../outside.gb',gb)
            with patch.object(catalog,'fetch',return_value=archive.getvalue()):
                assert 'Installed' in catalog.install(c.games,'tobu')
                assert (c.games/'Tobu Tobu Girl.gb').exists()
            await ws.send_str('!storage')
            assert 'GiB free' in await ws.receive_str()
            await ws.send_str('NPEJK|0,0,50,-100')
            await asyncio.sleep(.1)
            assert [a.args[2] for a in c.device.write.call_args_list[-8:]]==[16383,-32767,255,255,1,0,0,0]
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
with tempfile.TemporaryDirectory() as td:
    c.games=Path(td); c.gaming.CFG=Path(td);c.root=MagicMock();c.dashboard=MagicMock()
    f=c.games/'Grand Theft Auto - Liberty City Stories.iso'
    f.touch()
    assert c.psp_gta()==f
    with patch.object(c.gaming,'moonlight',return_value=['moonlight-qt']),patch.object(c,'run_player') as run:
        (c.gaming.CFG/'stream-host').write_text('gaming-pc')
        for name in ('Left 4 Dead','Cricket 07'):
            c.stream(name)
            run.assert_called_with(['moonlight-qt','stream','gaming-pc',name])
print('GTA PSP discovery and direct Sunshine game commands passed')
