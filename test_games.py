import os,sys,subprocess,tempfile,zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from unittest.mock import patch
with tempfile.TemporaryDirectory() as td:
    home=Path(td);os.environ['HOME']=td
    import gaming as g
    g.configure()
    files=lambda:{f.relative_to(home):f.read_bytes() for f in home.rglob('*') if f.is_file()}
    before=files()
    g.configure()
    assert before==files()
    assert len(ET.parse(g.CFG/'es_systems.cfg').getroot())==7
    assert 'InternalResolution = 1' in g.PSP.read_text()
    g.PSP.write_text('preserve');g.configure();assert g.PSP.read_text()=='preserve'
    for key in g.PORT_NAMES:
        subprocess.run(['bash','-n',g.PORTS/(key+'.sh')],check=True)
    for key in ('GTA-III','GTA-Vice-City','java-1.12.2','bedrock-arm64'):
        assert subprocess.run(['bash','run-game.sh','port',key],capture_output=True).returncode==3
    launcher=g.PORTS/'java-1.7.10/launch.sh'
    launcher.write_text('#!/bin/bash\necho "$VISUTE_EDITION"\n');launcher.chmod(0o755)
    assert subprocess.check_output(['bash','run-game.sh','port','java-1.7.10']).strip()==b'java-1.7.10'
    with zipfile.ZipFile(home/'bad.zip','w') as z:z.writestr('../escape','bad')
    try:g.unpack(home/'bad.zip',home/'tmp')
    except ValueError:pass
    else:raise AssertionError()
    print('Idempotence, ES systems, safe archive paths, local hooks and missing assets passed')
    if '--sources' in sys.argv:
        g.ARM=True
        g.provision()
        for f in g.M['cores']:print('CORE',f,g.core(f))
        print('SOURCE AUDIT deferred:',(g.CFG/'deferred.txt').read_text().splitlines())

import emerald
doc=emerald.Titles(emerald.SITES['Push Square · PSP'])
doc.feed('<script>ad()</script><iframe src="https://ads.test"></iframe><a href="https://tracker.test">Tracker</a><a href="/games/psp/game">My Game</a><a href="/games/foo?track=1">Other</a>')
assert doc.rows==['My Game']
assert emerald.NoRedirect().redirect_request(None,None,None,None,None,None) is None
with patch.object(g.shutil,'which',return_value='/usr/bin/moonlight-qt'):
    assert g.moonlight()==['moonlight-qt']
with patch.object(g.shutil,'which',side_effect=[None,'flatpak']),patch.object(g.subprocess,'run',return_value=subprocess.CompletedProcess([],0)):
    assert g.moonlight()==['flatpak','run',g.M['moonlight']]
print('Green Emerald isolated reader and Moonlight launch paths passed')
