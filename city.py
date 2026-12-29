"""Local-only application import. No downloads or privileged execution."""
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

def install(src,games,key='gtavc',external=None):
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
