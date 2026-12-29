"""Per-player setup. Third-party packages are never executed by the root installer."""
import hashlib,json,os,platform,shutil,subprocess,sys,tempfile,zipfile,stat
from pathlib import Path
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'games.json').read_text())
HOME=Path.home()
ROM=HOME/'roms'
DATA=HOME/'.local/share/visute'
CORES=DATA/'cores'
CFG=HOME/'.config/visute'
PM=HOME/'.local/share/PortMaster'
PORTS=ROM/'ports'
PSP=HOME/'.var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SYSTEM/ppsspp.ini'
MINE=HOME/'.minetest/games/mineclonia'
ARM=platform.machine()=='aarch64' and sys.maxsize>2**32
PORT_NAMES=['Mineclonia','PortMaster','GTA-III','GTA-Vice-City',*M['minecraft']]
def write(p,content,mode=0o644,managed=False):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists() and not managed:return
    if p.exists() and p.read_text()==content:return
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as f:f.write(content)
    os.chmod(f.name,mode);os.replace(f.name,p)
def core(name):
    for n in [name]+(['pcsx_rearmed'] if name=='swanstation' else []):
        for f in [*Path('/usr/lib').glob('*/libretro/'+n+'_libretro.so'),CORES/(n+'_libretro.so')]:
            if f.is_file():return f
def configure():
    for d in [HOME/'Games',CFG,CORES,ROM/'bios/dc',PORTS/'gta3',PORTS/'gtavc',*(ROM/k for k in M['systems']),*(PORTS/k for k in M['minecraft'])]:d.mkdir(parents=True,exist_ok=True)
    settings={'input_joypad_driver':'udev','input_autodetect_enable':'true','video_driver':'gl','video_threaded':'true','video_vsync':'true','system_directory':str(ROM/'bios'),'input_player1_joypad_index':'0','input_exit_emulator_btn':'9','quit_press_twice':'false','input_hold_fast_forward_btn':'6','config_save_on_exit':'false'}
    pad={k+'_btn':str(i) for k,i in zip('b a y x l r select start l3 r3'.split(),[0,1,2,3,4,5,7,8,10,11])}
    pad.update({k+'_axis':v for k,v in zip('left right up down l_x_plus l_x_minus l_y_plus l_y_minus r_x_plus r_x_minus r_y_plus r_y_minus l2 r2'.split(),'-0 +0 -1 +1 +0 -0 +1 -1 +3 -3 +4 -4 +2 +5'.split())})
    settings.update({'input_player1_'+k:v for k,v in pad.items()})
    cfg=lambda d:''.join(f'{k} = "{v}"\n' for k,v in d.items())
    write(CFG/'retroarch.cfg',cfg(settings),managed=True)
    write(HOME/'.config/retroarch/autoconfig/udev/VISUTE Pad.cfg',cfg({'input_device':'VISUTE Pad','input_driver':'udev',**{'input_'+k:v for k,v in pad.items()}}),managed=True)
    backend=os.getenv('VISUTE_PSP_BACKEND',M['psp']['backend']).upper()
    if backend not in ('OPENGL','VULKAN'):raise ValueError('Set VISUTE_PSP_BACKEND to OPENGL or VULKAN')
    res=M['psp']['resolution']
    if res not in (1,2):raise ValueError('PSP resolution must be 1 or 2')
    write(PSP,f'[Graphics]\nGraphicsBackend = {backend}\nInternalResolution = {res}\nFrameSkip = 0\nAutoFrameSkip = False\nVSyncInterval = False\n')
    write(CFG/'mineclonia.conf','fullscreen = true\nfps_max = 45\nviewing_range = 64\nenable_dynamic_shadows = false\n')
    write(CFG/'mineclonia.gptk','left_analog_up = w\nleft_analog_down = s\nleft_analog_left = a\nleft_analog_right = d\nright_analog_as_mouse = true\na = space\nb = esc\ny = i\nx = e\nl2 = mouse_right\nr2 = mouse_left\nstart = esc\n')
    for key in PORT_NAMES:
        write(PORTS/(key+'.sh'),'#!/bin/bash\nexec /opt/gaming/run-game port '+key+'\n',0o755)
    root=ET.Element('systemList')
    for key,(title,_,extensions) in M['systems'].items():
        node=ET.SubElement(root,'system')
        for field,value in dict(name=key,fullname=title,path=str(ROM/key),extension=' '.join('.'+ext for ext in (extensions+' '+extensions.upper()).split()),command='/opt/gaming/run-game '+key+' %ROM%',platform=key,theme=key).items():
            ET.SubElement(node,field).text=value
    ET.indent(root)
    xml=ET.tostring(root,encoding='unicode')+'\n'
    write(CFG/'es_systems.cfg',xml,managed=True)
    write(HOME/'.emulationstation/es_systems.cfg',xml)
def fetch(url,dest,checksum=None):
    subprocess.run(['curl','-q','-fsSL','--proto','=https','--proto-redir','=https','--connect-timeout','12','--max-time','320','--retry','1','--max-filesize','268435456','-o',str(dest),url],check=True)
    size=dest.stat().st_size
    if not size:raise ValueError('Empty file')
    h=hashlib.sha256()
    if checksum and len(checksum)==40:
        h=hashlib.sha1(b'blob '+str(size).encode()+b'\0')
    with dest.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    if checksum and h.hexdigest()!=checksum:raise ValueError('Checksum mismatch')
    print('Fetched',url.split('?')[0],h.hexdigest(),flush=True)
def unpack(src,dest):
    with zipfile.ZipFile(src) as z:
        if sum(f.file_size for f in z.infolist())>800*1024**2:raise ValueError('Package too large')
        for f in z.infolist():
            p=Path(f.filename)
            if p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe archive member')
            out=Path(z.extract(f,dest))
            if f.external_attr>>16 & 0o111:out.chmod(0o755)
def armfile(f):
    with f.open('rb') as fp:h=fp.read(20)
    if h[:6]!=b'\x7fELF\x02\x01' or h[18:20]!=b'\xb7\0':raise ValueError('Expected ARM64 ELF')
def provision():
    failures=[]
    selection=CFG/'selection-v10'
    enabled=set(selection.read_text().split()) if selection.exists() else None
    def attempt(name,fn):
        try:
            if shutil.disk_usage(HOME).free<1600*1024**2:raise ValueError('Low storage')
            with tempfile.TemporaryDirectory(dir=DATA) as d:fn(Path(d))
        except Exception as e:
            print('DEFERRED',name,e,flush=True);failures.append(name)
    def mine(d):
        for url in M['mineclonia']:
            try:
                fetch(url,d/'game.zip')
                dest=d/'tree';unpack(d/'game.zip',dest)
                game=next(p.parent for p in dest.rglob('game.conf') if (p.parent/'mods').is_dir())
                MINE.parent.mkdir(parents=True,exist_ok=True)
                game.rename(MINE);return
            except Exception as e:
                shutil.rmtree(d/'tree',ignore_errors=True);print('Mineclonia source failed',e)
        raise RuntimeError('Install Mineclonia in Luanti Content if offline')
    if not MINE.exists():attempt('Mineclonia',mine)
    if ARM:
        for name in M['cores']:
            code={'vbam':'mgba','mupen64plus_next':'mupen64plus-next','snes9x':'bsnes-mercury-performance','genesis_plus_gx':'genesisplusgx','pcsx_rearmed':'swanstation'}.get(name,name)
            if enabled is not None and code not in enabled:continue
            def getcore(d):
                filename=name+'_libretro.so'
                fetch(M['core_url']+filename+'.zip',d/'core.zip')
                unpack(d/'core.zip',d/'tree');f=d/'tree'/filename;armfile(f);f.rename(CORES/filename)
            if not core(name):attempt(name,getcore)
        def duck(d):
            fetch(M['duckstation'],d/'latest')
            asset=next(a for a in json.loads((d/'latest').read_text())['assets'] if a['name']=='DuckStation-arm64.AppImage')
            digest=asset['digest'].split(':')[1]
            if len(digest)!=64:raise ValueError('Missing publisher digest')
            f=d/'DuckStation';fetch(asset['browser_download_url'],f,digest);armfile(f);f.chmod(0o755);f.rename(DATA/f.name)
        if (enabled is None or 'swanstation' in enabled) and not (DATA/'DuckStation').exists():attempt('DuckStation',duck)
        def portmaster(d):
            url,digest=M['portmaster']
            fetch(url,d/'pm.zip',digest);unpack(d/'pm.zip',d/'tree')
            root=d/'tree/PortMaster'
            for f in ['gptokeyb','PortMaster.sh']:(root/f).chmod(0o755)
            root.rename(PM)
        if not PM.exists():attempt('PortMaster',portmaster)
        if (PM/'control.txt').is_file():
            if not (PORTS/'PortMaster').exists() and not (PORTS/'PortMaster').is_symlink():(PORTS/'PortMaster').symlink_to(PM)
            for name,digest in M['runtimes'].items():
                target=PM/'libs'/name
                def runtime(d):
                    fetch(M['runtime_url']+name,d/name,digest)
                    with (d/name).open('rb') as f:
                        if f.read(4)!=b'hsqs':raise ValueError('Bad squashfs')
                    target.parent.mkdir(exist_ok=True)
                    (d/name).rename(target)
                if not target.exists():attempt(name,runtime)
                alias=target.with_name(name.replace('.aarch64',''))
                if target.exists() and not alias.exists() and not alias.is_symlink():alias.symlink_to(name)
    else:print('Reduced installation. ARM64 downloads skipped.')
    write(CFG/'deferred.txt','\n'.join(failures),managed=True)
def moonlight():
    if shutil.which('moonlight-qt'):return ['moonlight-qt']
    if shutil.which('flatpak') and subprocess.run(['flatpak','info',M['moonlight']],capture_output=True).returncode==0:
        return ['flatpak','run',M['moonlight']]
    return []
def verify():
    import city
    def report(label,ok):print('OK     ' if ok else 'MISSING',label)
    report('Moonlight Qt',moonlight())
    print('VISUTE ·',platform.machine(),HOME)
    for cmd in ["retroarch","luanti","flatpak"]:report(cmd,shutil.which(cmd))
    for key in M['cores']:report(key,core(key))
    for p in [PSP,MINE/'game.conf',DATA/'DuckStation',PM/'gptokeyb',*(PM/'libs'/r for r in M['runtimes']),CFG/'retroarch.cfg',CFG/'es_systems.cfg',Path('/dev/uinput')]:report(p,p.is_file() or p.is_char_device())
    report('PPSSPP',shutil.which('flatpak') and subprocess.run(['flatpak','info','--user',M['psp']['app']],capture_output=True).returncode==0)
    for k,(_,_,ext) in M['systems'].items():
        report('Content '+k,any(p.is_file() and p.suffix[1:].lower() in ext.split() for p in (ROM/k).glob('*')))
    for f in ['bios7.bin','bios9.bin','firmware.bin','dc/dc_boot.bin','dc/dc_flash.bin']:report('Optional firmware '+f,(ROM/'bios'/f).is_file())
    report('PS1 BIOS (check region)',any((ROM/'bios').glob('[sS][cC][pP][hH]*.[bB][iI][nN]')) or any((HOME/'.local/share/duckstation/bios').glob('*.bin')))
    for key,exe,marker in [('gta3','re3','gta3.dat'),('gtavc','reVC','gta_vc.dat')]:
        base=city.folder(HOME/'Games',key)
        try:
            f=city.validate(base,key)
            report(key+' '+exe,os.access(f,os.X_OK))
        except (OSError,ValueError) as e:report(key+' '+str(e),False)
    for k in M['minecraft']:report(k+' launcher',os.access(PORTS/k/'launch.sh',os.X_OK))
    if not os.getenv('DISPLAY'):print('GPU DEFERRED • run --verify inside the graphical session');return
    for args in [['glxinfo','-B'],['vulkaninfo','--summary']]:
        try:
            r=subprocess.run(args,timeout=12,capture_output=True,text=True)
            print('\n'.join(s for s in r.stdout.splitlines() if any(x in s for x in ['direct rendering','renderer string','version string','deviceName','deviceType'])))
            report(args[0]+' hardware',r.returncode==0 and not any(t in r.stdout.lower() for t in ('llvmpipe','softpipe','swrast')) and ('direct rendering: Yes' in r.stdout if args[0]=='glxinfo' else 'deviceName' in r.stdout))
        except (OSError,subprocess.TimeoutExpired) as e:print('GPU CHECK FAILED',e)
if __name__=='__main__':
    {'configure':configure,'provision':provision,'verify':verify}[sys.argv[1]]()
