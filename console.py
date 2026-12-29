import gaming
import city
import pixelboost as boost
import queue, catalog
import tempfile, shutil, urllib.parse
import asyncio, secrets, subprocess as sp, threading, pathlib, os, json, socket, ipaddress
import tkinter as tk
from tkinter import filedialog, messagebox
from aiohttp import web
import qrcode
from PIL import ImageTk
from evdev import UInput, AbsInfo, ecodes as ec

Path=pathlib.Path
games=Path.home()/'Games'
formats={'gba':'mgba','gb':'gambatte','gbc':'gambatte','nes':'nestopia','sfc':'bsnes','smc':'bsnes','md':'genesis','gen':'genesis','z64':'mupen','n64':'mupen','v64':'mupen','iso':'psp','cso':'psp','pbp':'psp'}
formats.update(nds='melonds',cue='swanstation',chd='swanstation',m3u='swanstation',gdi='flycast',cdi='flycast')
def systems_files():
    for sysid,(_,_,ext) in gaming.M['systems'].items():
        for p in (gaming.ROM/sysid).glob('*'):
            if p.is_file() and p.suffix[1:].lower() in ext.split():yield p
# Linux assigns joystick button indices by ascending key code.
buttons=dict(zip('BAYXLRFST',[304,305,307,308,310,311,313,314,315]))
axes={ec.ABS_X:('W','E'),ec.ABS_Y:('U','D')}
buttons.update(J=317,K=318)
# SDL Linux enumerates these axes by ABS code. Keep legacy pad button indices.
extra={ec.ABS_RX:32767,ec.ABS_RY:32767,ec.ABS_Z:255,ec.ABS_RZ:255,ec.ABS_HAT0X:1,ec.ABS_HAT0Y:1}
mapping=('03000000341200005356000001000000,VISUTE Pad,a:b0,b:b1,x:b2,y:b3,back:b7,start:b8,'
         'leftshoulder:b4,rightshoulder:b5,leftstick:b10,rightstick:b11,leftx:a0,lefty:a1,'
         'rightx:a3,righty:a4,lefttrigger:a2,righttrigger:a5,dpup:h0.1,dpright:h0.2,dpdown:h0.4,dpleft:h0.8,platform:Linux,')
def apply(pad,keys):
    keys,_,raw=keys.partition('|')
    try:analog=[max(-100,min(100,int(t)))*32767//100 for t in raw.split(',')]
    except ValueError:analog=[]
    dual=len(analog)==4
    if not dual:analog=(analog if len(analog)==2 else [0,0])+[0,0]
    for k,n in buttons.items():pad.write(ec.EV_KEY,n,int(k in keys))
    for n,v in zip(extra,[*analog[2:],255*('N' in keys),255*('P' in keys),int('E' in keys)-int('W' in keys),int('D' in keys)-int('U' in keys)]):
        pad.write(ec.EV_ABS,n,v)
    for i,(n,(a,b)) in enumerate(axes.items()):
        pad.write(ec.EV_ABS,n,32767*((b in keys)-(a in keys)) if not dual and (a in keys or b in keys) else analog[i])
    pad.syn()
events=queue.Queue(maxsize=4)
in_game=False
active_process=None
keyboard=None
def run_player(cmd,cwd=None,stderr=None):
    global active_process
    env=os.environ.copy()
    env['SDL_GAMECONTROLLERCONFIG']=mapping
    with sp.Popen(cmd,cwd=cwd,env=env,stderr=stderr) as proc:
        active_process=proc
        try:
            if proc.wait():raise sp.CalledProcessError(proc.returncode,cmd)
        finally:active_process=None

async def exit_home():
    proc=active_process
    if not in_game or proc is None or proc.poll() is not None:
        if not in_game and not events.full():events.put_nowait('escape')
        return '!HOME'
    # BTN_MODE is the tenth joystick button. Ordinary input packets cannot press it.
    if proc.args[0]=='retroarch':
        device.write(ec.EV_KEY,ec.BTN_MODE,1);device.syn()
        try:await asyncio.sleep(.16)
        finally:device.write(ec.EV_KEY,ec.BTN_MODE,0);device.syn()
    elif keyboard is not None:
        keys=[ec.KEY_LEFTALT,ec.KEY_F4]
        try:
            for k in keys:keyboard.write(ec.EV_KEY,k,1);keyboard.syn()
            await asyncio.sleep(.10)
        finally:
            for k in reversed(keys):keyboard.write(ec.EV_KEY,k,0);keyboard.syn()
    else:return '!USE KEYBOARD'
    for _ in range(25):
        if proc.poll() is not None:return '!HOME'
        await asyncio.sleep(.1)
    return '!CHECK TV • ALT+F4'

def navigate(before,after):
    if in_game:return
    def state(s):
        keys,_,raw=s.partition('|')
        try:x,y=map(int,raw.split(',')[:2])
        except ValueError:x=y=0
        return set(keys+('E' if x>60 else 'W' if x< -60 else '')+('D' if y>60 else 'U' if y< -60 else ''))
    new=state(after)-state(before)
    for key,action in [('W','left'),('E','right'),('U','up'),('D','down'),('A','return'),('Y','h'),('X','l'),('T','6'),('B','escape')]:
        if key in new and not events.full():events.put_nowait(action)
token=secrets.token_urlsafe(20)
owner=None
device=None
status='Starting receiver'
mouse=None
def pointer(data):
    if mouse is None:return
    fields=data[1:].split(',')
    if fields==['left'] or fields==['right']:
        btn=ec.BTN_LEFT if fields[0]=='left' else ec.BTN_RIGHT
        for state in (1,0):mouse.write(ec.EV_KEY,btn,state);mouse.syn()
    elif len(fields)==3:
        try:dx,dy,w=map(int,fields)
        except ValueError:return
        for axis,value,cap in [(ec.REL_X,dx,180),(ec.REL_Y,dy,180),(ec.REL_WHEEL,w,4)]:
            if value:mouse.write(ec.EV_REL,axis,max(-cap,min(cap,value)))
        mouse.syn()

import ludo
room=ludo.Room()
seats=[None]*4
pads=[]
guests=[None]*4
def pad_for(i):
    return pads[i] if i<len(pads) else device if i==0 else None
def release(i,keys=''):
    pad=pad_for(i)
    if pad is not None:apply(pad,keys)
def update_status():
    global owner,status
    owner=seats[0]
    n=sum(x is not None for x in seats)
    status=f'{n}/4 phones' if n else 'Ready to pair'

async def table_updates(ws,i):
    version=None;shown=False
    while not ws.closed:
        snapshot=room.state()
        if version!=snapshot['v']:
            if snapshot['active'] or shown:
                if not shown:release(i)
                await ws.send_str('~'+json.dumps(snapshot))
            shown=snapshot['active'];version=snapshot['v']
        await asyncio.sleep(.09)

async def play(req):
    if req.headers.get('Origin')!='http://'+req.host or not ipaddress.ip_address(req.remote).is_private: raise web.HTTPForbidden()
    ws=web.WebSocketResponse(max_msg_size=128,heartbeat=8)
    await ws.prepare(req)
    i=None;task=None
    try:
        auth=await ws.receive(timeout=5)
        if auth.type!=web.WSMsgType.TEXT:return ws
        secret,_,client=auth.data.partition(':')
        if not secrets.compare_digest(secret.encode(),token.encode()):return ws
        free=[j for j,v in enumerate(seats) if v is None]
        if not free:
            await ws.send_str('!FULL • 4 PHONES');return ws
        i=next((j for j in free if client and guests[j]==client),free[0])
        seats[i]=ws;guests[i]=client;room.connect(i,True);update_status()
        await ws.send_str(f'P{i+1} • CONNECTED')
        if i==0 and mouse is not None:await ws.send_str('TOUCHPAD')
        task=asyncio.create_task(table_updates(ws,i))
        held=''
        while not ws.closed:
            try:m=await ws.receive(timeout=.65 if held else 30)
            except asyncio.TimeoutError:
                if held:release(i);held=''
                continue
            if m.type!=web.WSMsgType.TEXT:break
            data=m.data
            if room.active:
                if held:release(i);held=''
                if data.startswith('~'):
                    rev,_,action=data[1:].partition(':')
                    if rev.isascii() and rev.isdigit():room.action(i,int(rev),action)
                continue
            if data.startswith('~'):continue
            if data.startswith(('!','@','#')):
                if i!=0:continue
                if data=='!storage':
                    await ws.send_str('$'+city.summary(games));continue
                if held:release(i);held=''
                if data=='!home':
                    try:await ws.send_str(await exit_home())
                    except OSError:await ws.send_str('!USE KEYBOARD')
                elif data.startswith('#'):
                    try:
                        if data=='#get':d=boost.read()
                        else:
                            key,value=json.loads(data[1:]);d=boost.change(key,value)
                        await ws.send_str('#'+json.dumps(d))
                    except (ValueError,TypeError,OSError):await ws.send_str('#error')
                elif data.startswith('@'):pointer(data)
                continue
            if i==0:navigate(held,data)
            held=data;release(i,held)
    except (asyncio.TimeoutError,ConnectionError):pass
    finally:
        if task:task.cancel()
        if i is not None and seats[i] is ws:
            seats[i]=None;room.connect(i,False);update_status()
            try:release(i)
            except OSError:pass
        if task:await asyncio.gather(task,return_exceptions=True)
        await ws.close()
    return ws
refresh_needed=threading.Event()
uploading=False
async def upload(req):
    global uploading
    if (req.headers.get('Origin')!='http://'+req.host or not ipaddress.ip_address(req.remote).is_private
        or not secrets.compare_digest(req.headers.get('Authorization','').encode(),('Bearer '+token).encode())):
        raise web.HTTPForbidden()
    if uploading: raise web.HTTPConflict(text='Transfer in progress')
    filename=req.query.get('name','')
    ext=Path(filename).suffix[1:].lower()
    size=req.content_length
    cover=ext in ('jpg','jpeg','png','webp')
    if cover and (not size or size>8388608 or not any(f.stem==Path(filename).stem and f.suffix[1:].lower() in formats for f in games.iterdir())):
        raise web.HTTPBadRequest(text='Import the matching game first. Cover limit 8 MiB.')
    if (not cover and ext not in formats) or not filename.isprintable() or filename.startswith('.') or len(filename.encode())>200 or '/' in filename or chr(92) in filename:
        raise web.HTTPBadRequest(text='Choose an unpacked ROM with a simple filename')
    if not size or size>2*1024**3 or size+1024**3>shutil.disk_usage(games).free:
        raise web.HTTPBadRequest(text='File too large or storage low')
    dest=games/filename
    uploading=True
    try:
        with tempfile.NamedTemporaryFile(dir=games) as tmp:
            async for chunk in req.content.iter_chunked(256*1024):
                tmp.write(chunk)
            if tmp.tell()!=size: raise web.HTTPBadRequest()
            tmp.flush()
            if cover:
                from PIL import Image
                try:
                    with Image.open(tmp.name) as im:
                        if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>8000000:raise ValueError()
                        im.verify()
                except Exception:raise web.HTTPBadRequest(text='Choose a valid cover up to 8 megapixels.')
            try: os.link(tmp.name,dest)
            except FileExistsError: raise web.HTTPConflict(text='Game already exists')
        refresh_needed.set()
        return web.Response(text='Imported • '+filename)
    finally: uploading=False

async def store(req):
    if (owner is None or owner.closed or not ipaddress.ip_address(req.remote).is_private
        or req.headers.get('Origin')!='http://'+req.host
        or not secrets.compare_digest(req.headers.get('Authorization','').encode(),('Bearer '+token).encode())):
        raise web.HTTPForbidden()
    key=req.match_info.get('key')
    if key is None:return web.json_response(catalog.listing(games))
    if key not in catalog.TITLES:raise web.HTTPNotFound()
    result=await asyncio.to_thread(catalog.install,games,key)
    refresh_needed.set()
    return web.Response(text=result)

async def page(req):
    return web.FileResponse(Path(__file__).with_name('pad.html'),headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY'})
def listen():
    global status,device,mouse,keyboard
    try:
        for _ in range(4):
            try:pads.append(UInput({ec.EV_KEY:list(buttons.values())+[ec.BTN_MODE],ec.EV_ABS:[(a,AbsInfo(0,-32767,32767,0,0,0)) for a in axes]+[(a,AbsInfo(0,0 if v==255 else -v,v,0,0,0)) for a,v in extra.items()]},name='VISUTE Pad',vendor=0x1234,product=0x5653,version=1,bustype=ec.BUS_USB))
            except OSError:break
        device=pads[0] if pads else None
        try:
            mouse=UInput({ec.EV_KEY:[ec.BTN_LEFT,ec.BTN_RIGHT],ec.EV_REL:[ec.REL_X,ec.REL_Y,ec.REL_WHEEL]},name='VISUTE Touchpad')
        except OSError:mouse=None
        try:
            keyboard=UInput({ec.EV_KEY:list(range(1,59))+[ec.KEY_F4]},name='VISUTE Shortcuts')
        except OSError:keyboard=None
        app=web.Application()
        app.add_routes([web.get('/',page),web.get('/play',play),web.post('/import',upload),web.post('/catalog',store),web.post('/catalog/{key}',store)])
        status='Ready to pair'
        web.run_app(app,host='0.0.0.0',port=8787,handle_signals=False,print=None)
    except Exception as e: status='Receiver error • '+str(e)
def addresses():
    data=json.loads(sp.check_output(['ip','-j','-4','addr']))
    return [a['local'] for i in data for a in i['addr_info'] if a['scope']=='global' and ipaddress.ip_address(a['local']).is_private]
def play_city(key='gtavc'):
    global in_game,played
    try:exe=city.validate(city.folder(games,key),key)
    except (ValueError,OSError) as e:return messagebox.showinfo('Classic GTA',str(e)+' • Press C for local setup.')
    if not messagebox.askyesno('Classic GTA','Run '+str(exe)+'? Only continue if you trust this engine.',default='no'):return
    in_game=True
    root.withdraw()
    log=gaming.CFG/'last-port.log'
    try:
        exe.chmod(0o700)
        with log.open('w') as output:run_player([str(exe)],cwd=exe.parent,stderr=output)
        played=True
    except (OSError,sp.CalledProcessError) as e:
        detail=''
        if log.is_file():
            with log.open('rb') as f:detail=f.read(600).decode(errors='replace')
        messagebox.showerror('Launch failed',str(e)+'\n'+detail+'\nCheck engine libraries and classic data. See '+str(log))
    finally:
        in_game=False
        root.deiconify();root.focus_force()
        dashboard.go(0)

def psp_gta():
    import re
    for base in (games,gaming.ROM/'psp'):
        for p in sorted(base.glob('*')):
            name=re.sub('[^a-z0-9]','',p.stem.lower())
            if p.is_file() and p.suffix.lower() in ('.iso','.cso','.pbp') and ('gta' in name or 'grandtheftauto' in name):
                return p

def play_psp_gta():
    if not shutil.which('flatpak') or sp.run(['flatpak','info',gaming.M['psp']['app']],capture_output=True).returncode:
        return messagebox.showinfo('GTA on PSP','PPSSPP is missing. Run setup with 4 then A on ARM64.')
    p=psp_gta()
    if not p:
        name=filedialog.askopenfilename(title='Choose your own GTA PSP dump (Liberty City Stories or Vice City Stories)',filetypes=[('PSP game','*.iso *.cso *.pbp *.ISO *.CSO *.PBP')])
        if not name:return
        src=Path(name)
        if not src.is_file() or src.suffix.lower() not in ('.iso','.cso','.pbp'):return
        p=gaming.ROM/'psp'/('GTA - '+src.name)
        try:
            if src.stat().st_size+city.RESERVE>shutil.disk_usage(games).free:raise ValueError('Leave at least 1 GiB free.')
            if not messagebox.askyesno('PSP import','Copy '+src.name+' into your PSP library and play?'):return
            with tempfile.NamedTemporaryFile(dir=p.parent) as tmp:
                with src.open('rb') as f:shutil.copyfileobj(f,tmp)
                tmp.flush();os.link(tmp.name,p)
            refresh_needed.set()
        except (OSError,ValueError) as e:return messagebox.showerror('PSP import',str(e))
    launch(p)

def play_port(p,duck=False):
    global played,in_game
    in_game=True
    root.withdraw()
    try:
        with (gaming.CFG/'last-port.log').open('w') as log:
            cmd=['bash',str(gaming.HERE/'run-game.sh'),'duckstation' if duck else 'ports',str(p)]
            run_player(cmd,stderr=log)
            played=True
    except sp.CalledProcessError:
        messagebox.showerror('Port unavailable','Check the files and runtimes in Settings → Diagnostics. See ~/.config/visute/last-port.log')
    except OSError as e:messagebox.showerror('Launch failed',str(e))
    finally:
        in_game=False
        root.deiconify();root.focus_force()

def launch(p):
    global played,in_game
    played=False
    sysid=p.parent.name if p.parent.parent==gaming.ROM else None
    core=gaming.M['systems'][sysid][1] if sysid else formats[p.suffix[1:].lower()]
    if core=='ppsspp':core='psp'
    if core=='mgba' and (gaming.CFG/'use-vbam').exists() and gaming.core('vbam'):core='vbam'
    if core=='ports':
        if p.stem in ('GTA-III','GTA-Vice-City'):return play_city('gta3' if p.stem=='GTA-III' else 'gtavc')
        if p.stem not in ('PortMaster','Mineclonia') and not messagebox.askyesno('Local port','Run '+p.name+'? Only run trusted local software.',default='no'):return
        return play_port(p)
    if core=='swanstation' and (gaming.DATA/'DuckStation').is_file() and (gaming.CFG/'use-duckstation').exists():
        return play_port(p,True)
    d=boost.read()
    if core=='psp':
        if d['mode']!='Balanced':
            try:boost.psp(d)
            except (OSError,UnicodeError):
                messagebox.showwarning('PixelBoost','PSP settings unavailable. Using emulator settings.')
        cmd=['flatpak','run','--filesystem='+str(p.parent)+':ro','org.ppsspp.PPSSPP',str(p)]
    else:
        name={'mupen':'mupen64plus_next','genesis':'genesis_plus_gx','bsnes':'snes9x'}.get(core,core)
        lib=gaming.core(name) or next(Path('/usr/lib').glob('*/libretro/*'+core+'*_libretro.so'),None)
        if not lib: return messagebox.showinfo('Missing core','Run setup in repair mode to install '+core)
        cfg=games.parent/'.config/visute/pad.cfg'
        cfg.write_text('input_joypad_driver = "udev"\ninput_player1_joypad_index = "0"\ninput_player1_l_x_plus_axis = "+0"\ninput_player1_l_x_minus_axis = "-0"\ninput_player1_l_y_plus_axis = "+1"\ninput_player1_l_y_minus_axis = "-1"\n'+''.join(f'input_player1_{b}_btn = "{i}"\n' for i,b in zip([0,1,2,3,4,5,7,8],'b a y x l r select start'.split()))+''.join(f'input_player1_{b}_axis = "{a}"\n' for b,a in zip('left right up down'.split(),['-0','+0','-1','+1'])))
        if (gaming.CFG/'retroarch.cfg').exists():cfg.write_text((gaming.CFG/'retroarch.cfg').read_text())
        with cfg.open('a') as out:out.write(boost.config(d))
        cmd=['retroarch','-f','--appendconfig',str(cfg),'-L',str(lib),str(p)]
    in_game=True
    root.withdraw()
    try:
        if core!='psp' and d['mode'] in boost.MODES[2:]:
            cmd[2:2]=['--set-shader',str(Path(boost.__file__).with_name('boost'+str(boost.MODES.index(d['mode']))+'.glslp'))]
        try:run_player(cmd)
        except sp.CalledProcessError:
            if '--set-shader' not in cmd or not messagebox.askyesno('PixelBoost','Game launch failed. Retry with Balanced graphics?'):raise
            del cmd[2:4]
            cfg.write_text(cfg.read_text().split('input_hold_fast_forward_btn')[0]+boost.config(dict(d,mode='Balanced')))
            run_player(cmd)
        played=True
    except (OSError,sp.CalledProcessError) as e: messagebox.showerror('Launch failed',str(e))
    finally:
        while not events.empty():events.get_nowait()
        in_game=False
        root.deiconify();root.focus_force()
bg='#090e1c';fg='#f2f6ff';lime='#bdff51';panel='#192339'
def label(parent,s,size,color=fg):
    return tk.Label(parent,text=s,font=('DejaVu Sans',size,'bold'),bg=bg,fg=color)
def qr(url,title):
    w=tk.Toplevel(root,bg=bg)
    w.title(title)
    img=ImageTk.PhotoImage(qrcode.make(url,box_size=max(2,min(7,root.winfo_screenheight()//70))).get_image())
    lab=tk.Label(w,image=img);lab.image=img;lab.pack(padx=24,pady=12)
    label(w,title,13).pack(pady=8)
    before=sum(room.state()['online'])
    def paired():
        n=sum(room.state()['online'])
        if n>before or n==4:w.destroy()
        else:w.after(200,paired)
    if url.startswith('http://'):w.after(200,paired)
    w.bind('<Escape>',lambda e:w.destroy());w.focus_force();w.grab_set()
def table_url():
    try:ips=addresses()
    except (OSError,ValueError,sp.CalledProcessError):return ''
    if not ips:return ''
    ip=sorted(ips,key=lambda a:a.startswith('10.42.'),reverse=True)[0]
    return f'http://{ip}:8787/#{token}'
def pair():
    ips=addresses()
    if not ips: return messagebox.showinfo('Phone','Connect to Wi-Fi, Ethernet or start the hotspot.')
    for ip in sorted(ips,key=lambda a:a.startswith('10.42.'),reverse=True):
        if len(ips)==1 or messagebox.askyesno('Choose network','Pair using '+ip+'?'):
            qr(f'http://{ip}:8787/#{token}',ip+'   •   Scan with phone   /   Esc to close');break
def hotspot():
    name='VISUTE-Play'
    if name in sp.getoutput('nmcli -g NAME connection show --active').splitlines():
        if messagebox.askyesno('Offline','Stop VISUTE hotspot?'):
            sp.run(['nmcli','connection','down',name])
            sp.run(['nmcli','connection','delete',name])
        return
    if not messagebox.askyesno('Offline play','Switch off the current Wi-Fi connection and create a shared hotspot? Ethernet may be shared.'):return
    pw=secrets.token_hex(8)
    try:
        sp.run(['nmcli','device','wifi','hotspot','con-name',name,'ssid',name,'password',pw],check=True)
        qr(f'WIFI:T:WPA;S:{name};P:{pw};;',name+'   /   '+pw+'   •   Then choose Phone')
    except sp.CalledProcessError: messagebox.showerror('Wi-Fi','Check wireless country, NetworkManager permissions and AP support.')
def import_game():
    import shutil
    f=filedialog.askopenfilename(title='Choose an unpacked game from local storage or USB')
    if not f:return
    p=Path(f)
    if p.suffix[1:].lower() not in formats: return messagebox.showinfo('Unsupported format','Choose '+', '.join(formats))
    dest=games/p.name
    if dest.exists(): return messagebox.showinfo('Already imported',p.name)
    try: shutil.copyfile(p,dest);refresh()
    except OSError as e: dest.unlink(missing_ok=True);messagebox.showerror('Import failed',str(e))
def refresh():
    dashboard.refresh()
if __name__=='__main__':
    from ui import Launcher
    import sys
    threading.Thread(target=listen,daemon=True).start()
    root=tk.Tk()
    dashboard=Launcher(root,sys.modules[__name__])
    root.mainloop()
