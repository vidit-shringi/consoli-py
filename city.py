"""Local assets and optional unprivileged ARM64 engine setup."""
from pathlib import Path
import os, shutil, struct, tempfile

RESERVE=1024**3
def storage(games):
    usage=shutil.disk_usage(games)
    return dict(usable=usage.used+usage.free,used=usage.used,free=usage.free)
def summary(games):
    try:
        d=storage(games)
        return '    /    '.join(f'{d[k]/1024**3:.2f} GiB {k}' for k in ('usable','used','free'))
    except OSError:return 'Storage unavailable'

PORTS={'gtavc':('Vice City','reVC','gta_vc.dat'),'gta3':('GTA III','re3','gta3.dat')}
def folder(games,key='gtavc'):
    dest=games.parent/'roms/ports'/key
    old=games/'ViceCity'
    if key=='gtavc' and old.is_dir() and not (dest/'reVC').exists() and not (dest/'data').exists():return old
    return dest

def lookup(base,*parts):
    p=base
    for part in parts:
        p=next((f for f in p.iterdir() if f.name.casefold()==part.casefold()),None)
        if p is None or p.is_symlink():raise ValueError('Missing '+ '/'.join(parts))
    if not p.is_file() or not p.stat().st_size:raise ValueError('Empty or invalid '+p.name)
    return p

def assets(base,key):
    if not base.is_dir() or base.is_symlink():raise ValueError('Choose a local game folder.')
    lookup(base,'data',PORTS[key][2])
    lookup(base,'models','gta3.img')

def engine(exe,key):
    if exe.is_symlink() or not exe.is_file():raise ValueError('Select a regular engine file')
    with exe.open('rb') as f:h=f.read(64)
    arch=(2,183) if struct.calcsize('P')==8 else (1,40)
    if len(h)!=64 or h[:4]!=b'\x7fELF' or h[5]!=1 or (h[4],int.from_bytes(h[18:20],'little'))!=arch or int.from_bytes(h[16:18],'little') not in (2,3):
        raise ValueError(f'Expected a {arch[0]*32}-bit ARM Linux {PORTS[key][1]} executable. Windows EXEs cannot run here.')
    return exe

def validate(base,key='gtavc',external=None):
    assets(base,key)
    return engine(external or lookup(base,PORTS[key][1]),key)

def plan(src,games,key='gtavc',external=None):
    src=src.resolve()
    dest=folder(games,key)
    if dest.is_symlink():raise ValueError('Linked destination refused.')
    validate(src,key,external)
    if dest.resolve()==src:
        if external and (dest/PORTS[key][1]).exists():raise ValueError('Existing engine kept. Choose a clean folder.')
        return external.stat().st_size if external else 0
    if dest.exists() and any(dest.iterdir()):raise ValueError(f'Files already in {dest}. Select that folder to finish setup or move it aside first.')
    if dest.resolve().is_relative_to(src) or src.is_relative_to(dest.resolve()):raise ValueError('Choose a separate source folder.')
    size=external.stat().st_size if external else 0
    for f in src.rglob('*'):
        if f.is_symlink() or not (f.is_file() or f.is_dir()):raise ValueError('Only regular files and directories are supported.')
        if f.is_file():size+=f.stat().st_size
    if size+RESERVE>storage(games)['free']:raise ValueError('Not enough room to leave 1 GiB free.')
    return size

# Opt-in only. Pinned third-party engine files are never executed by setup.
RELEASE='https://raw.githubusercontent.com/Jai-JAP/RPi-GTA-re/2aed01f80121b45e4521288d86d857a2707174a9/'
BLOBS={'gtavc':('4a4e5650a4e2e258412e0868c0f0b847cf6740ba','e538bc53789b20dc59c569eab2ba9a5124062c83'),
       'gta3':('388a3210362af9e38da9eb40e20654a40f5bab8d','880b014652111c185e8374908a710e096e5011c1')}
def download_port(tmp,key):
    import gaming
    name=PORTS[key][1]
    for suffix,digest,foldername in zip(('-rel-arm64.zip','-gamefiles.zip'),BLOBS[key],('bin','support')):
        path=tmp/(name+suffix)
        gaming.fetch(RELEASE+path.name,path,digest)
        gaming.unpack(path,tmp/foldername)
    options=[p for p in (tmp/'bin').rglob('*') if p.is_file() and p.name.lower().startswith(name.lower())]
    for p in options:
        try:engine(p,key)
        except ValueError:continue
        return p,tmp/'support'
    raise ValueError('ARM64 executable not found in release.')
def lowercase(stage):
    for p in sorted(stage.rglob('*'),key=lambda q:len(q.parts),reverse=True):
        target=p.with_name(p.name.lower())
        if p==target:continue
        if target.exists():raise ValueError('Case collision: '+p.name)
        p.rename(target)
def overlay(stage,support):
    dirs={'anim','audio','data','models','movies','mss','skins','text','txd','neo','modloader'}
    for p in support.rglob('*'):
        if not p.is_file():continue
        parts=[v.lower() for v in p.relative_to(support).parts]
        if '__macosx' in parts:continue
        start=next((i for i,v in enumerate(parts) if v in dirs),None)
        if start is None:
            if p.suffix.lower() not in ('.ini','.cfg','.txt'):continue
            start=len(parts)-1
        dest=stage.joinpath(*parts[start:])
        if dest.suffix in ('.sh','.exe','.dll','.so') or dest.name in ('revc','re3'):continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
def automatic(src,games,key):
    if struct.calcsize('P')!=8:raise ValueError('Use ARM64 VISUTE for automatic installation.')
    if folder(games,key).resolve()==src.resolve():raise ValueError('Select a separate original folder for automatic setup. Use manual mode for in-place repair.')
    if storage(games)['free']<RESERVE+200*1024**2:raise ValueError('Insufficient staging space.')
    with tempfile.TemporaryDirectory(dir=games) as tmp:
        exe,support=download_port(Path(tmp),key)
        return install(src,games,key,exe,support)

def install(src,games,key='gtavc',external=None,support=None):
    size=plan(src,games,key,external)
    dest=folder(games,key)
    dest.parent.mkdir(parents=True,exist_ok=True)
    same=src.resolve()==dest.resolve()
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.city-') as temp:
        stage=dest if same else Path(temp)/key
        def copy(a,b):
            if Path(a).stat().st_size+RESERVE>storage(dest.parent)['free']:raise ValueError('Space changed. Install cancelled.')
            return shutil.copyfile(a,b)
        if not same:
            shutil.copytree(src,stage,symlinks=True,copy_function=copy)
            stage.chmod(0o700)
            if any(p.is_symlink() for p in stage.rglob('*')):raise ValueError('Source changed during copy.')
        name=PORTS[key][1]
        if not same:
            lowercase(stage)
            if support:overlay(stage,support)
        if external:
            candidate=Path(temp)/'engine'
            copy(external,candidate)
            engine(candidate,key).chmod(0o700)
            os.link(candidate,stage/name)
        exe=validate(stage,key)
        exe.chmod(0o700)
        if exe.name!=name:exe.rename(stage/name)
        if not same:stage.rename(dest)
    return 'Installed • Press Enter to launch'

if __name__=='__main__':
    import sys
    key='gta3' if sys.argv[1]=='GTA-III' else 'gtavc'
    try:
        exe=validate(folder(Path.home()/'Games',key),key)
        os.chdir(exe.parent)
        os.execv(str(exe),[str(exe)])
    except (ValueError,OSError) as e:
        print(str(e),file=sys.stderr)
        sys.exit(3)
