"""Ad-free, fixed-origin homebrew downloads. No URL or file path supplied by clients."""
import io, os, tempfile, zipfile, shutil, threading, urllib.request, urllib.parse
from pathlib import Path

FOLDERS={'NES':'Nintendo Entertainment System','GB':'GameBoy','GBA':'GameBoy Advance'}
TITLES={
 'nova':('Nova the Squirrel','NES','Nova the Squirrel.nes'),
 'bob':('Bobl','NES','Bobl (v1.1).nes'),
 'space':('Spacegulls','NES','Spacegulls (v1.1).nes'),
 'tobu':('Tobu Tobu Girl','GB','Tobu Tobu Girl.zip'),
 'sheep':('Sheep It Up','GB','Sheep It Up.zip'),
 'kaiju':('KaijuFeeder','GB','KaijuFeeder.zip'),
 'celeste':('Celeste Classic','GBA','Celeste Classic (v1.0).zip'),
 'bat':('Super Bat Puncher • Demo','NES','Super Bat Puncher (Demo).nes'),
 'gun':('Gunman Clive • Demo','GB','Gunman Clive (USA) (Demo).zip'),
}
HUB='https://raw.githubusercontent.com/gbadev-org/games/5959586dbc2faf0e4e60351bc5761242ebccae2d/entries/'
EXTRA={
 "attack-on-voxelburg": [
  "Attack on Voxelburg",
  "GBA",
  "attack-on-voxelburg/voxelburg_jam.gba"
 ],
 "butano-fighter": [
  "Butano Fighter",
  "GBA",
  "butano-fighter/butano-fighter.gba"
 ],
 "dippy0615_gba-grand-prix": [
  "GBA Grand Prix",
  "GBA",
  "dippy0615_gba-grand-prix/files/GBAGrandPrix_jam.gba"
 ],
 "cyber-rush": [
  "Cyber Rush",
  "GBA",
  "cyber-rush/CyberRush.gba"
 ],
 "fighter19_ninja-tower": [
  "Ninja Tower",
  "GBA",
  "fighter19_ninja-tower/files/tower_game_jam.gba"
 ],
 "coin-fall": [
  "Coin Fall",
  "GBA",
  "coin-fall/Coin_Fall_jam.gba"
 ],
 "camo-swan_english-tea-racing": [
  "English Tea Racing GBA",
  "GBA",
  "camo-swan_english-tea-racing/files/English_tea_racing.gba"
 ],
 "edefelice_lander-advance": [
  "Lander Advance",
  "GBA",
  "edefelice_lander-advance/files/lander-advance_jam.gba"
 ],
 "codename-b_gba-minesweeper-6d": [
  "GBA MINESWEEPER 6D",
  "GBA",
  "codename-b_gba-minesweeper-6d/files/MINESWEEPER6D_jam.gba"
 ]
}
TITLES.update(EXTRA)
LIMIT=8*1024*1024
lock=threading.Lock()
class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def source(key):
    _,platform,name=TITLES[key]
    if key in EXTRA:return HUB+urllib.parse.quote(name)
    return 'https://buildbot.libretro.com/assets/cores/'+urllib.parse.quote('Nintendo - '+FOLDERS[platform]+'/'+name)
def fetch(key):
    with urllib.request.build_opener(Direct).open(source(key),timeout=18) as r:
        if r.status!=200:raise ValueError()
        return r.read(LIMIT+1)
def decode(key,raw):
    title,system,filename=TITLES[key]
    if len(raw)>LIMIT:raise ValueError()
    if filename.endswith('.zip'):
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            valid=('.gb','.gbc') if system=='GB' else ('.gba',)
            members=[f for f in archive.infolist() if f.filename.lower().endswith(valid) and not f.filename.startswith('__MACOSX/') and not Path(f.filename).name.startswith('._')]
            if len(members)!=1 or members[0].file_size>LIMIT:raise ValueError()
            with archive.open(members[0]) as rom:raw=rom.read(LIMIT+1)
    if len(raw)<1024 or len(raw)>LIMIT:raise ValueError()
    ext=system.lower()
    if system=='NES':
        if raw[:4]!=b'NES\x1a' or len(raw)<16400:raise ValueError()
    elif system=='GB':
        if raw[0x104:0x108]!=bytes.fromhex('ceed6666') or (sum(raw[0x134:0x14e])+25)%256:raise ValueError()
        if raw[0x143] in (128,192):ext='gbc'
    elif raw[0xb2]!=150 or (sum(raw[0xa0:0xbe])+25)%256:raise ValueError()
    return title+'.'+ext,raw
def installed(games,key):
    return any((games/(TITLES[key][0]+'.'+x)).is_file() for x in ('gb','gbc','gba','nes'))
def listing(games):
    return [dict(id=k,name=v[0],system=v[1],installed=installed(games,k)) for k,v in TITLES.items()]
def install(games,key):
    if key not in TITLES:return 'Unknown game'
    if not lock.acquire(False):return 'A download is already running'
    try:
        if installed(games,key):return 'Already installed'
        if shutil.disk_usage(games).free<2*LIMIT:return 'Not enough storage'
        name,data=decode(key,fetch(key))
        with tempfile.NamedTemporaryFile(dir=games) as f:
            f.write(data);f.flush();os.link(f.name,games/name)
        return 'Installed • '+name
    except FileExistsError:return 'Already installed'
    except (ValueError,zipfile.BadZipFile,RuntimeError,EOFError):return 'Invalid download. No file installed.'
    except Exception:return 'Download failed. Check the Pi connection and retry.'
    finally:lock.release()
