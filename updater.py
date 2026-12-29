"""VISUTE framework channel for Raspberry Pi OS Lite Trixie."""
import ctypes, fcntl, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

APP = Path('/opt/visute')
CHANNEL = 'https://github.com/vidit-shringi/consoli-py/releases'
LIMIT = 16 * 1024 * 1024
REQUIRED = {'setup.sh','session.sh','console.py','ui.py','updater.py','revision','version','pad.html'}
def version(tag):
    if not re.fullmatch(r'preview-[1-9][0-9]{0,8}-[1-9][0-9]{0,8}',tag):
        raise ValueError('Unsupported release label')
    return tuple(map(int,tag.split('-')[1:]))

def current():
    file = APP/'version'
    return file.read_text().strip() if file.exists() else 'legacy'

def download(path,limit):
    result = subprocess.run(['/usr/bin/curl','-q','-fsSL','--proto','=https','--proto-redir','=https',
        '--connect-timeout','10','--max-time','60','--max-filesize',str(limit),CHANNEL+path],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if result.returncode or len(result.stdout)>limit:
        raise RuntimeError('Cannot fetch the release. Check internet, clock and GitHub access, then retry.')
    return result.stdout

last_release=None
def check(reinstall=False):
    global last_release
    data = json.loads(download('/latest/download/visute.json',8192))
    if data['target']!='visute-trixie-v1' or not re.fullmatch('[0-9a-f]{64}',data['sha256']):
        raise ValueError('Incompatible framework package')
    tag = data['version']
    new = version(tag)
    last_release=data
    old = current()
    if reinstall and old==tag:return data
    if old!='legacy' and new<=version(old): return None
    return data

def unpack(blob,info,stage):
    if hashlib.sha256(blob).hexdigest()!=info['sha256']:
        raise ValueError('Download checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=z.namelist()
        if not REQUIRED.issubset(names) or len(set(names))!=len(names) or len(names)>256:
            raise ValueError('Incomplete or duplicate package contents')
        if sum(i.file_size for i in z.infolist())>LIMIT:
            raise ValueError('Framework too large')
        for name in names:
            if not re.fullmatch('[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,99}',name):
                raise ValueError('Invalid filename')
            dst=stage/name
            dst.write_bytes(z.read(name))
            dst.chmod(0o644)
            if name.endswith('.py'): compile(dst.read_bytes(),name,'exec')
            if name.endswith('.sh'): subprocess.run(['/bin/bash','-n',str(dst)],check=True)
    if (stage/'version').read_text().strip()!=info['version'] or not re.fullmatch('[0-9a-f]{40}',(stage/'revision').read_text().strip()):
        raise ValueError('Incorrect package version')

def swap(a,b):
    # Exchange on the same Linux filesystem, leaving both directories intact.
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(a),-100,os.fsencode(b),2):
        n=ctypes.get_errno()
        raise OSError(n,os.strerror(n))

def install(info):
    tag=info['version']
    version(tag)
    blob=download('/download/'+tag+'/VISUTE-framework.zip',LIMIT)
    stage=Path(tempfile.mkdtemp(prefix='visute.backup-',dir=APP.parent))
    try:
        unpack(blob,info,stage)
        for script in ('install-games.sh','run-game.sh'):
            if (stage/script).exists():(stage/script).chmod(0o755)
        stage.chmod(0o755)
        os.sync()
        swap(APP,stage)
    except Exception:
        shutil.rmtree(stage)
        raise
    print('Installed',tag,'— previous launcher saved at',stage)

def main(args):
    if APP.is_symlink() or not all((APP/f).is_file() for f in ('revision','console.py','setup.sh')) or 'VERSION_CODENAME=trixie' not in Path('/etc/os-release').read_text():
        raise RuntimeError('Requires an installed VISUTE preview on Raspberry Pi OS Trixie.')
    if os.geteuid()!=0: raise RuntimeError('Run this installer with sudo.')
    if args != ["rollback"] and subprocess.run(["/usr/bin/python3","-I","-c","import tkinter, aiohttp, qrcode, evdev; from PIL import ImageTk"],stderr=subprocess.DEVNULL).returncode:
        raise RuntimeError("Missing dependencies. Run sudo apt update && sudo apt install python3-tk python3-aiohttp python3-qrcode python3-evdev python3-pil.imagetk and retry.")
    if subprocess.run(['pgrep','-f',r'python3 +(/opt/visute/)?(console|ui)\.py( |$)']).returncode==0:
        raise RuntimeError('Quit the launcher with Q first.')
    with (APP.parent/'.visute-update.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args==['rollback']:
            backups=[p for p in APP.parent.glob('visute.backup-*') if not p.is_symlink() and (p/'setup.sh').is_file()]
            if not backups: raise RuntimeError('No previous framework found.')
            latest=max(backups,key=lambda p:p.stat().st_ctime_ns)
            if input('Restore '+str(latest)+'? [y/N] ').lower()=='y':
                swap(APP,latest)
                print('Restored previous version. Run sudo reboot.')
            return
        print('Checking for VISUTE framework updates...',flush=True)
        reinstall=len(args)==2 and args[0].startswith('reinstall-')
        if reinstall:args=[args[0][10:],args[1]]
        info=check(reinstall)
        if not info:
            print('Already up to date.',current())
            return
        if args:
            if args!=[info['version'],info['sha256']]: raise RuntimeError('Release changed. Please check again.')
        elif input('Install '+info['version']+' and back up the current launcher? [y/N] ').lower()!='y': return
        install(info)
        if reinstall and APP==Path('/opt/visute'):
            Path('/opt/gaming/version').unlink(missing_ok=True)
        if not args: print('Run sudo reboot, then reconnect your phone.')

if __name__=='__main__':
    try: main(sys.argv[1:])
    except Exception as e: sys.exit('Update stopped: '+str(e))
