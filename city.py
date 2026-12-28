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

def folder(games):return games/'ViceCity'
def validate(base):
    if not base.is_dir() or base.is_symlink():raise ValueError('Choose a local game folder.')
    def lookup(*parts):
        p=base
        for part in parts:
            p=next((f for f in p.iterdir() if f.name.casefold()==part.casefold()),None)
            if p is None or p.is_symlink():raise ValueError('Missing '+ '/'.join(parts))
        if not p.is_file() or not p.stat().st_size:raise ValueError('Empty or invalid '+p.name)
        return p
    exe=lookup('reVC')
    with exe.open('rb') as f:h=f.read(64)
    arch=(2,183) if struct.calcsize('P')==8 else (1,40)
    if len(h)!=64 or h[:4]!=b'\x7fELF' or h[5]!=1 or (h[4],int.from_bytes(h[18:20],'little'))!=arch or int.from_bytes(h[16:18],'little') not in (2,3):
        raise ValueError(f'Expected a {arch[0]*32}-bit ARM Linux reVC executable.')
    lookup('data','gta_vc.dat')
    lookup('models','gta3.img')
    return exe

def plan(src,games):
    src=src.resolve()
    dest=folder(games)
    if dest.exists() or dest.is_symlink():raise ValueError('ViceCity folder already exists. No files replaced.')
    if games.resolve().is_relative_to(src):raise ValueError('Choose a separate source folder.')
    validate(src)
    size=0
    for f in src.rglob('*'):
        if f.is_symlink() or not (f.is_file() or f.is_dir()):raise ValueError('Only regular files and directories are supported.')
        if f.is_file():size+=f.stat().st_size
    if size+RESERVE>storage(games)['free']:raise ValueError('Not enough room to leave 1 GiB free.')
    return size

def install(src,games):
    plan(src,games)
    with tempfile.TemporaryDirectory(dir=games,prefix='.city-') as temp:
        stage=Path(temp)/'vc'
        def copy(a,b):
            if Path(a).stat().st_size+RESERVE>storage(games)['free']:raise ValueError('Space changed. Install cancelled.')
            return shutil.copyfile(a,b)
        shutil.copytree(src,stage,symlinks=True,copy_function=copy)
        stage.chmod(0o700)
        if any(p.is_symlink() for p in stage.rglob('*')):raise ValueError('Source changed during copy.')
        validate(stage).chmod(0o700)
        if folder(games).exists():raise ValueError('Already installed.')
        stage.rename(folder(games))
    return 'Installed • Press Enter to launch'
