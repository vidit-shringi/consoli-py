import redblood as rb
from pathlib import Path
from unittest.mock import patch
import tempfile,io,zipfile,threading
def archive(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for name,data in files:z.writestr(name,data)
    return b.getvalue()
def reject(fn):
    try:fn()
    except (ValueError,FileExistsError):return
    raise AssertionError('Unsafe input accepted')
with tempfile.TemporaryDirectory() as d:
    games=Path(d);stop=threading.Event()
    def install(name,data,length=None):
        return rb.install(io.BytesIO(data),name,games,length or len(data),print,stop)
    rom=b'NES\x1a'+bytes(16396)
    reject(lambda:install('game.zip',archive([('setup.exe',b'MZ')])))
    reject(lambda:install('game.zip',archive([('../first.nes',rom)])))
    reject(lambda:install('game.zip',archive([('first.nes',rom),('next.nes',rom)])))
    reject(lambda:install('fake.iso',b'MZ'+bytes(35000)))
    reject(lambda:install('bad.iso',b'not PSP'))
    reject(lambda:install('game.nes',rom,len(rom)+1))
    for url in ['http://example.org/game.nes','https://example.org/game.exe','https://a@example.org/1.iso','https://example.org/foo%2f1.iso']:
        reject(lambda:rb.check_url(url))
    stop.set();reject(lambda:install('game.nes',rom));stop.clear()
    assert not list(games.iterdir())
    install('game.zip',archive([('a/first.nes',rom)]))
    reject(lambda:install('first.nes',rom))
    assert (games/'first.nes').read_bytes()==rom
    data=bytearray(40960)
    data[32768:32775]=b'\x01CD001\x01'
    data[32926:32930]=(18).to_bytes(4,'little')
    data[32934:32938]=(2048).to_bytes(4,'little')
    data[36864:36885]=b'PSP_GAME UMD_DATA.BIN'
    install('example.iso',data)
    with patch.object(rb.web,'build_opener') as opener:
        u='https://example.org/game.nes?token=test'
        response=opener.return_value.open.return_value.__enter__.return_value
        response.status=200;response.geturl.return_value=u;response.headers={}
        response.read.side_effect=[rom,b'']
        rb.transfer(u,games,print,stop)
        assert (games/'game.nes').read_bytes()==rom
    assert len(list(games.iterdir()))==3
print('Red Blood link, ZIP, PSP markers, cancellation, duplicates, traversal and PC rejection passed')
import webseed,urllib.request as web
fixture=b'd4:infod5:filesld6:lengthi16400e4:pathl9:first.neseee4:name4:demoe8:url-listl29:https://archive.org/download/ee'
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'demo.torrent'
    path.write_bytes(fixture)
    url,size=webseed.source(path,rb.FORMATS)
    assert size==len(rom) and url=='https://archive.org/download/demo/first.nes'
    with patch.object(rb.web,'build_opener') as opener:
        response=opener.return_value.open.return_value.__enter__.return_value
        response.status=200;response.headers={};response.read.side_effect=[rom,b'']
        rb.transfer(path,Path(d),print,stop)
        assert (Path(d)/'first.nes').read_bytes()==rom
        response.headers={'Content-Length':'200'}
        reject(lambda:rb.transfer(path,Path(d),print,stop))
    for bad in [fixture[:-2],fixture.replace(b'archive.org',b'example.org'),fixture.replace(b'first.nes',b'../ab.nes'),b'l'*60]:
        path.write_bytes(bad);reject(lambda:webseed.source(path,rb.FORMATS))
    handler=webseed.ArchiveOnly()
    for u in ('http://archive.org/a','https://archive.org.bad.test/x','https://archive.org/account/login'):
        reject(lambda:handler.redirect_request(web.Request(url),None,302,'',{},u))
    assert handler.redirect_request(web.Request(url),None,302,'',{},'https://ia1.us.archive.org/test').host=='ia1.us.archive.org'
print('Local torrent metadata, HTTPS-only transfer, size and redirect restrictions passed')
