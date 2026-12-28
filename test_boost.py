from pathlib import Path
import tempfile
import pixelboost as pb
with tempfile.TemporaryDirectory() as tmp:
    pb.ROOT=Path(tmp)
    assert pb.read()==pb.defaults()
    ini=pb.ROOT/'ppsspp.ini'
    ini.write_text('[Graphics]\nInternalResolution = 1\nVSync = True\n[Controls]\nOther = 5\n')
    for m in pb.MODES:
        pb.change('mode',m)
        for speed in pb.SPEEDS:
            pb.change('speed',speed)
            d=pb.read()
            conf=pb.config(d)
            assert 'input_exit_emulator_btn = "9"' in conf and 'quit_press_twice = "false"' in conf
            assert 'input_hold_fast_forward_btn = "6"' in conf
            assert f'fastforward_ratio = "{speed}.0"' in conf
            assert ('video_shader_enable = "true"' in conf)==(m in pb.MODES[2:])
            if m!='Balanced':
                pb.psp(d,pb.ROOT)
                data=ini.read_text()
                assert data.count('InternalResolution')==1 and 'VSync = True' in data and '[Controls]' in data
                assert 'InternalResolution = '+('1' if m=='Original' else '2') in data
    for k,v in [('mode','invalid'),('speed',100),('fps','true'),('path','/tmp')]:
        try:pb.change(k,v)
        except ValueError:continue
        raise AssertionError()
    print('PixelBoost profiles, PSP INI preservation and speed limits passed')
