import city,struct,tempfile
from pathlib import Path
from unittest.mock import patch

def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('invalid import passed')

with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    games=base/'games';games.mkdir()
    src=base/'usb';src.mkdir()
    for name in ('DATA/GTA_VC.DAT','models/gta3.img'):
        p=src/name;p.parent.mkdir();p.write_bytes(b'test')
    exe=src/'reVC';exe.write_bytes(b'MZ')
    reject(lambda:city.plan(src,games))
    bits=struct.calcsize('P')
    exe.write_bytes(b'\x7fELF'+bytes([2 if bits==8 else 1,1])+bytes(10)+bytes([2,0,183 if bits==8 else 40,0])+bytes(44))
    link=src/'link';link.symlink_to(exe);reject(lambda:city.plan(src,games));link.unlink()
    with patch.object(city,'storage',return_value={'free':city.RESERVE}):reject(lambda:city.plan(src,games))
    with patch.object(city,'storage',return_value={'free':city.RESERVE*2}):
        assert city.plan(src,games)==72
        assert 'Installed' in city.install(src,games)
        reject(lambda:city.install(src,games))
        assert city.validate(city.folder(games)).stat().st_mode & 0o100
    assert 'free' in city.summary(games)
    print('Local staging, architecture, reserve, existing folder and storage checks passed')
    gta=base/'iii';(gta/'data').mkdir(parents=True);(gta/'models').mkdir()
    (gta/'data/gta3.dat').write_bytes(b'iii')
    (gta/'models/gta3.img').write_bytes(b'iii')
    dest=city.folder(games,'gta3');dest.mkdir()
    reject(lambda:city.plan(gta,games,'gta3'))
    city.install(gta,games,'gta3',exe)
    assert city.validate(dest,'gta3').name=='re3'
    assert city.validate(city.folder(games)).name=='reVC'
    reject(lambda:city.install(gta,games,'gta3',exe))
    (dest/'re3').unlink()
    city.install(dest,games,'gta3',exe)
    assert city.validate(dest,'gta3').is_file()
    print('GTA III, separate engine, pre-created directory and in-place repair passed')
    assert (city.folder(games)/'data/gta_vc.dat').exists()
    assert (src/'DATA/GTA_VC.DAT').exists()
    support=base/'support/wrapper/Data';support.mkdir(parents=True)
    (support/'New.dat').write_text('test')
    city.overlay(dest,base/'support')
    assert (dest/'data/new.dat').read_text()=='test'

if __name__=='__main__' and '--sources' in __import__('sys').argv:
    import subprocess
    for key in city.PORTS:
        with tempfile.TemporaryDirectory() as tmp:
            engine,support=city.download_port(Path(tmp),key)
            print('Port archive',key,engine.name,[str(p.relative_to(support)) for p in support.rglob('*') if p.is_file()][:5])
            for line in subprocess.check_output(['readelf','-d',str(engine)],text=True).splitlines():
                if 'NEEDED' in line:print(line)
