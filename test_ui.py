"""Exercise Tk rendering and keyboard control without physical hardware."""
import os,tempfile,sys
from pathlib import Path
from unittest.mock import Mock
with tempfile.TemporaryDirectory() as d:
    os.environ['HOME']=d
    import ui
    import tkinter as tk
    root=tk.Tk()
    def fail(*exc):raise exc[1]
    root.report_callback_exception=fail
    wizard=ui.Wizard(root)
    root.update()
    for key in ['return','return','space','space','right','down','down','up','return','return']:
        wizard.key(key)
    assert 'mgba' in (ui.CONF/'selection').read_text()
    root=tk.Tk()
    root.report_callback_exception=fail
    api=Mock(status='Ready',games=Path(d),formats={'gba':1},played=True)
    api.systems_files.return_value=[]
    api.refresh_needed.is_set.return_value=False
    launcher=ui.Launcher(root,api)
    root.update()
    assert launcher.wall and len(launcher.hits)>=8
    for i in range(19):(Path(d)/f'Orbit {i}.gba').touch()
    launcher.refresh()
    for k in ['right','h','f','return','f','tab','left','up','tab','tab','escape']:
        launcher.key(k);root.update()
    assert len(launcher.favs)==1
    api.launch.assert_called_once()
    launcher.key("4");launcher.key("g");launcher.key("t");launcher.key("v");root.update()
    assert launcher.visual==dict(mode="Enhanced HD",speed=3,fps=True)
    from unittest.mock import patch
    import time
    with patch.object(ui.updater,'check',return_value=None),patch.object(ui.messagebox,'askyesno',return_value=False) as notice:
        launcher.key('u')
        for i in range(100):
            root.update();time.sleep(.01)
            if notice.called:break
        notice.assert_called_once()
    for game in Path(d).glob("Orbit *.gba"):game.unlink()
    launcher.key("1");root.update()
    if os.getenv("VISUTE_CAPTURE"):
        import subprocess
        subprocess.run(["import","-window","root","VISUTE-Home.png"],check=True)
    api.room=ui.ludo.Room()
    api.table_url.return_value='http://192.0.2.1:8787/#test-only'
    launcher.key('6');root.update()
    assert launcher.page==7 and api.room.active and launcher.table_qr
    for i in range(4):api.room.connect(i,True)
    launcher.draw();root.update()
    if os.getenv("VISUTE_CAPTURE"):
        subprocess.run(["import","-window","root","VISUTE-Ludo.png"],check=True)
    launcher.key('escape');root.update();assert not api.room.active
    launcher.key("5");root.update()
    assert launcher.page==6
    if os.getenv("VISUTE_CAPTURE"):
        subprocess.run(["import","-window","root","VISUTE-Play.png"],check=True)
    for i in range(2):
        launcher.key('return');launcher.key('return');root.update()
        assert launcher.match.running
        launcher.key('right');launcher.key('escape');root.update()
        assert launcher.match is None and launcher.page==6
        launcher.key('right')
    launcher.key('return');api.play_psp_gta.assert_called_once()
    launcher.key('escape')
    launcher.key("c");root.update();assert launcher.page==5 and 'usable' in launcher.disk
    launcher.key("right");assert launcher.city_key=="gta3"
    launcher.key("left");assert launcher.city_key=="gtavc"
    launcher.key("e");root.update();reader=root.grab_current();assert reader
    if os.getenv("VISUTE_CAPTURE"):
        subprocess.run(["import","-window","root","VISUTE-Red-Blood.png"],check=True)
    reader.destroy()
    with patch.object(ui.filedialog,'askdirectory',return_value='') as select:
        launcher.key('return');select.assert_called_once()
    launcher.key("b");root.update();assert launcher.page==4
    launcher.key("next");root.update();assert launcher.pos==9
    launcher.refresh();assert launcher.pos==9
    launcher.key("prior");launcher.key("down");assert launcher.pos==3
    launcher.key("escape");assert launcher.page==0
    root.destroy()
    print('Wizard and launcher passed')
