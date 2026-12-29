import io,json,tempfile,zipfile,hashlib
from pathlib import Path
from unittest.mock import patch
import updater as u

blob=Path('VISUTE-framework.zip').read_bytes()
info=json.loads(Path('visute.json').read_text())
with tempfile.TemporaryDirectory() as d:
    u.APP=Path(d)/'visute'
    u.APP.mkdir()
    old=u.APP/'old'
    old.touch()
    (u.APP/"setup.sh").touch()
    save=Path(d)/'Games'/'save'
    save.parent.mkdir();save.write_text('safe')
    assert u.version('preview-10-1')>u.version('preview-9-2')
    with patch.object(u,'download',return_value=json.dumps(info).encode()):
        assert u.check()==info
    malformed=io.BytesIO()
    with zipfile.ZipFile(malformed,'w') as z:
        for name in u.REQUIRED:z.writestr(name,'')
        z.writestr('../escaped','bad')
    bad=malformed.getvalue()
    for data,meta in [(blob+b'broken',info),(bad,dict(info,sha256=hashlib.sha256(bad).hexdigest()))]:
        with patch.object(u,'download',return_value=data):
            try:u.install(meta)
            except ValueError:pass
            else:raise AssertionError('Bad package accepted')
        assert old.exists() and not (Path(d)/'escaped').exists()
    with patch.object(u,'download',return_value=blob):
        with patch.object(u,'swap',side_effect=OSError('disk error')):
            try:u.install(info)
            except OSError:pass
            else:raise AssertionError()
        assert old.exists()
        u.install(info)
    with patch.object(u,'download',return_value=json.dumps(info).encode()):
        assert u.check() is None
        assert u.check(True)==info
    assert u.current()==info['version'] and (u.APP/'ultra.glsl').is_file()
    with patch.object(u.os,'geteuid',return_value=0),patch('builtins.input',return_value='y'),patch.object(u.subprocess,'run') as ps:
        ps.return_value.returncode=1
        with patch.object(u.Path,'read_text',return_value='VERSION_CODENAME=trixie'):
            u.main(['rollback'])
    assert old.exists() and save.read_text()=='safe'
print('Framework upgrade, corruption, unsafe archive, failed switch, current version and rollback passed')
