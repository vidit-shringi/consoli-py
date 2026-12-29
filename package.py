"""Build the exact same launcher payload for the image and online updates."""
import os, json, hashlib, zipfile
from pathlib import Path
from updater import version
tag='preview-'+os.getenv('GITHUB_RUN_NUMBER','1')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
version(tag)
files='ludo.py arcade.py games.json install-games.sh run-game.sh gaming.py glass.py obsidian.b64 redblood.py webseed.py setup.sh session.sh city.py console.py ui.py updater.py catalog.py pixelboost.py pad.html systems.webp drift.webp boost.glsl boost2.glslp boost3.glslp boost4.glslp'.split()
package=Path('VISUTE-framework.zip')
with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files: z.write(f)
    for mode in ('ultra','crt'):
        z.writestr(mode+'.glsl','#define '+mode.upper()+'\n'+Path('boost.glsl').read_text())
    z.writestr('version',tag+'\n')
    z.writestr('revision',os.getenv('GITHUB_SHA','0'*40)+'\n')
Path('visute.json').write_text(json.dumps(dict(version=tag,target='visute-trixie-v1',sha256=hashlib.sha256(package.read_bytes()).hexdigest()))+'\n')
