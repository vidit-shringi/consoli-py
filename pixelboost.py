"""VISUTE launch profiles. Only fixed mode names and speed limits enter configs."""
import os, json, threading, re, tempfile
from pathlib import Path
ROOT=Path.home()/'.config/visute'
MODES=('Original','Balanced','Enhanced HD','Ultra','Cinematic')
SPEEDS=(2,3,4)
LOCK=threading.RLock()
def defaults():
    return dict(mode='Balanced',speed=2,fps=False)
def read():
    with LOCK:
        try:
            d=json.loads((ROOT/'graphics.json').read_text())
            if d['mode'] in MODES and d['speed'] in SPEEDS and type(d['fps']) is bool:
                return {k:d[k] for k in defaults()}
        except (OSError,ValueError,KeyError,TypeError):pass
        return defaults()
def change(key,value):
    if key not in ('mode','speed','fps'):raise ValueError()
    if (key=='mode' and value not in MODES or key=='speed' and (type(value)!=int or value not in SPEEDS) or key=='fps' and type(value)!=bool):
        raise ValueError()
    with LOCK:
        ROOT.mkdir(parents=True,exist_ok=True)
        d=read();d[key]=value
        t=ROOT/'graphics.tmp';t.write_text(json.dumps(d));t.replace(ROOT/'graphics.json')
        return d
def cycle(key):
    values={'mode':MODES,'speed':SPEEDS,'fps':(False,True)}[key]
    return change(key,values[(values.index(read()[key])+1)%len(values)])
def config(d):
    mode=d['mode']
    settings=dict(input_hold_fast_forward_btn=6,input_exit_emulator_btn=9,input_exit_emulator="escape",quit_press_twice=False,input_enable_hotkey_btn='nul',input_enable_hotkey='nul',
        fastforward_ratio=f"{d['speed']:.1f}",fps_show=d['fps'],video_force_aspect=True,
        video_scale_integer=False,video_smooth=mode!='Original',video_shader_enable=False,
        config_save_on_exit=False)
    if mode in MODES[2:]:
        settings.update(video_driver='gl',video_shader_enable=True,video_shader=Path(__file__).resolve().with_name('boost'+str(MODES.index(mode))+'.glslp'))
    return ''.join(f'{k} = "{str(v).lower() if isinstance(v,bool) else v}"\n' for k,v in settings.items())
def psp(d,base=None):
    # Preserve the user's graphics options except for the selected resolution.
    folder=base or Path.home()/'.var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SYSTEM'
    folder.mkdir(parents=True,exist_ok=True)
    ini=folder/'ppsspp.ini'
    old=ini.read_bytes() if ini.exists() else b''
    s=old.decode('utf-8')
    line='InternalResolution = '+('2' if d['mode'] in MODES[2:] else '1')+'\n'
    m=re.search(r'(?im)^\[Graphics\][ \t]*\r?$',s)
    if not m:s=s.rstrip()+'\n[Graphics]\n'+line
    else:
        tail=s[m.end():].lstrip('\r\n')
        head,sep,rest=tail.partition('\n[')
        head=re.sub(r'(?im)^[ \t]*InternalResolution[ \t]*=.*(?:\n|$)','',head)
        s=s[:m.end()].rstrip('\r')+'\n'+line+head+sep+rest
    if old and not (folder/'ppsspp.ini.before-visute').exists():(folder/'ppsspp.ini.before-visute').write_bytes(old)
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
        f.write(s.encode('utf-8'))
    os.replace(f.name,ini)
