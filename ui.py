import glass, gaming, redblood, arcade, ludo
import city
from tkinter import filedialog
import updater
import pixelboost as boost
import catalog,threading,queue
"""Shared TV canvas, keyboard setup wizard and VISUTE launcher."""
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from PIL import Image, ImageTk, ImageOps, ImageFilter, ImageEnhance
import time,json,platform,subprocess,os
from functools import lru_cache
BASE=Path(__file__).resolve().parent
CONF=Path.home()/'.config/visute'
CONF.mkdir(exist_ok=True,parents=True)
G='#efd9b7'; W='#faf8f5'; M='#c2bcb7'; BG='#101011'; P='#262525'
SYSTEMS=[
 ('GAME BOY ADVANCE','mGBA','mgba',0),('NES','Nestopia','nestopia',1),
 ('GAME BOY COLOR','Gambatte','gambatte',2),('SNES','bsnes','bsnes-mercury-performance',3),
 ('NINTENDO 64','Mupen64Plus','mupen64plus-next',4),('PSP','PPSSPP','psp',5),
 ('MEGA DRIVE','Genesis Plus GX','genesisplusgx',-1)]
def board():
    try:return Path('/proc/device-tree/model').read_text().split(' Rev')[0].strip('\0')
    except OSError:return 'Raspberry Pi'
def load():
    try:
        d=json.loads((CONF/'library.json').read_text())
        if isinstance(d,dict):return d
    except (ValueError,OSError):pass
    return {}
class Screen:
    def __init__(self,root):
        self.root=root
        w,h=root.winfo_screenwidth(),root.winfo_screenheight()
        self.s=min(w/1600,h/900)
        root.geometry(f'{w}x{h}+0+0');root.configure(bg=BG);root.attributes('-fullscreen',True)
        self.c=tk.Canvas(root,width=int(1600*self.s),height=int(900*self.s),bg=BG,highlightthickness=0)
        self.c.place(relx=.5,rely=.5,anchor='center')
        self.refs=[];self.hits=[]
        self.sheet=Image.open(BASE/'systems.webp')
        self.c.bind('<Button-1>',self.click)
        root.bind('<Key>',lambda e:self.key(e.keysym.lower()) if e.widget.winfo_toplevel()==root else None)
        root.after(150,root.focus_force)
    def click(self,e):
        if getattr(self,"copying",False):return
        for x,y,w,h,fn in reversed(self.hits):
            if x<=e.x/self.s<=x+w and y<=e.y/self.s<=y+h:return fn()
    def clear(self):
        self.c.delete('all');self.refs=[];self.hits=[]
        home=getattr(self,'page',-1)==0
        self.wall=self.background(home)
        self.c.create_image(0,0,anchor='nw',image=self.wall)
    @lru_cache(2)
    def background(self,home):
        return ImageTk.PhotoImage(glass.scene(home).resize((round(1600*self.s),round(900*self.s))))
    def rect(self,x,y,w,h,color=P,border='',r=16):
        pts=[x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y]
        self.c.create_polygon(*[i*self.s for i in pts],smooth=True,fill=color,outline=border,width=max(1,4*self.s))
    def txt(self,x,y,t,size=24,col=W,anchor='w',style='normal',limit=0):
        import tkinter.font as font
        f=('DejaVu Sans Mono' if t.startswith('>') else 'DejaVu Sans',-max(9,int(size*self.s)),style)
        if limit:
            ft=font.Font(font=f)
            if ft.measure(t)>limit*self.s:
                t=t[:100]
                while t and ft.measure(t+'…')>limit*self.s:t=t[:-1]
                t+='…'
        return self.c.create_text(x*self.s,y*self.s,text=t,font=f,fill=col,anchor=anchor)
    def brand(self):
        for x in (46,75):self.c.create_polygon(*[n*self.s for n in (x,61,x+19,31,x+41,31,x+22,61)],fill=G)
        self.txt(121,49,'V I S U T E',28)
    def button(self,x,y,w,t,fn,active=False):
        self.rect(x,y,w,64,G if active else P,'' if active else '#484957')
        self.txt(x+w/2,y+32,t,23,BG if active else W,'center')
        self.hits.append((x,y,w,64,fn))
    @lru_cache(20)
    def photo(self,path,w,h,i):
        if i>=0:
            x=(54,600,1148)[i%3];y=349 if i<3 else 584
            im=self.sheet.crop((x,y,x+215,y+176))
        else:
            im=Image.open(path)
            if im.width*im.height>16000000:raise ValueError('oversized cover')
        return ImageTk.PhotoImage(ImageOps.fit(im,(int(w*self.s),int(h*self.s)),method=Image.Resampling.LANCZOS))
    def pic(self,x,y,w,h,path='',i=-1):
        try:p=self.photo(path,w,h,i)
        except (OSError,ValueError,Image.DecompressionBombError):return False
        self.refs.append(p);self.c.create_image(x*self.s,y*self.s,anchor='nw',image=p);return True
    def tiles(self,items,focus,chosen,fn):
        for n,(title,name,code,i) in enumerate(items):
            x=36+514*(n%3);y=291+207*(n//3)
            self.rect(x,y,496,185,'#12131b',G if n==focus else '#404251')
            if i>=0:self.pic(x+12,y+12,194,160,i=i)
            else:self.txt(x+95,y+93,'> '+code[:4].upper(),25,'#b09afa','center','bold italic')
            self.txt(x+218,y+78,title.replace('GAME BOY ','GAME BOY\n'),23,limit=259)
            self.txt(x+218,y+142,name,21,M)
            if chosen is not None:self.txt(x+449,y+30,'☑' if code in chosen else '☐',31,G if code in chosen else M)
            self.hits.append((x,y,496,185,lambda n=n:fn(n)))
class Wizard(Screen):
    def __init__(self,root):
        super().__init__(root)
        self.stage=0;self.pos=0;self.chosen={'mgba','nestopia'}
        self.items=[i for i in SYSTEMS if i[2]!='psp' or platform.machine()=='aarch64' and os.sys.maxsize>2**32]
        self.items.extend([('Nintendo DS','melonDS','melonds',-1),('PlayStation','SwanStation','swanstation',-1),('Dreamcast','Flycast','flycast',-1)])
        self.chosen={i[2] for i in self.items}
        self.draw()
    def toggle(self,n):
        self.pos=n;code=self.items[n][2]
        self.chosen.symmetric_difference_update([code]);self.draw()
    def key(self,k):
        if k=='escape':
            if self.stage==0:return self.root.destroy()
            self.stage-=1
        elif k in ('return','kp_enter'):
            if self.stage==3:
                (CONF/'selection').write_text(''.join(c+'\n' for c in sorted(self.chosen)))
                return self.root.destroy()
            self.stage+=1
        elif self.stage==2:
            if k=='space':return self.toggle(self.pos)
            self.pos=max(0,min(len(self.items)-1,self.pos+dict(left=-1,right=1,up=-3,down=3).get(k,0)))
        self.draw()
    def draw(self):
        self.clear();self.brand();self.txt(1550,46,board(),23,W,'e')
        for n,name in enumerate(['Network','Display','Emulators','Finish']):
            x=48+389*n
            self.txt(x,130,('✓' if n<self.stage else str(n+1))+'   '+name,27,G if n==self.stage else W if n<self.stage else M)
            self.rect(x,164,348,4,G if n<=self.stage else '#353644',r=1)
        self.txt(40,224,['Network connection','Check your display','Choose extra downloads','Review installation'][self.stage],50)
        if self.stage==2:
            off=self.pos//6*6;self.tiles(self.items[off:off+6],self.pos-off,self.chosen,lambda n:self.toggle(n+off))
            self.txt(45,741,'Arrows to browse    /    Space to select    /    Down for more systems',21,M)
        else:
            self.pic(45,296,1510,425,BASE/'drift.webp')
            self.rect(65,320,730,375,'#10111b')
            if self.stage==0:
                self.txt(100,380,'VISUTE Gaming Console',35,G)
                self.txt(100,449,'Installer dependencies downloaded',26)
                lines=subprocess.getoutput('nmcli -t -f DEVICE,STATE device status').splitlines()
                for n,l in enumerate(lines[:4]):self.txt(100,510+40*n,l,23,M,limit=640)
            elif self.stage==1:
                self.txt(100,395,f'{self.root.winfo_screenwidth()} × {self.root.winfo_screenheight()}',56,G)
                self.txt(100,486,'Check all four edges of this screen.',27)
                self.txt(100,550,'Press Enter if everything is visible.',25,M)
            else:
                self.txt(100,379,f'{len(self.chosen)} downloads enabled',34,G)
                for n,(_,name,code,_) in enumerate(i for i in self.items if i[2] in self.chosen):self.txt(100+(n//5)*345,445+44*(n%5),name,21)
                self.txt(44,750,'System packages are installed separately. PPSSPP uses Flathub.',21,M)
        self.button(45,812,215,'Esc   Back',lambda:self.key('escape'))
        self.button(1195,812,365,'Install selected  →' if self.stage==3 else 'Enter   Continue  →',lambda:self.key('return'),True)
if __name__=='__main__':
    root=tk.Tk();Wizard(root);root.mainloop()

class Launcher(Screen):
    def __init__(self,root,api):
        super().__init__(root)
        self.match=None;self.pick_game=0;self.api=api;self.data=load();self.page=0;self.pos=0;self.only=False
        self.disk=city.summary(api.games);self.copying=False;self.city_result=queue.Queue();self.city_note='';self.city_key='gtavc'
        self.checking=False;self.motion=0;self.remote=None;self.downloads=queue.Queue();self.notice="Select a title to install";self.downloading=False
        self.favs=set(self.data.get('favorites',[]));self.files=[]
        self.refresh();self.tick();self.poll()
    def refresh(self):
        if self.match:return
        items=[p for p in self.api.games.iterdir() if p.is_file() and p.suffix[1:].lower() in self.api.formats]
        if hasattr(self.api,'systems_files'):items.extend(self.api.systems_files())
        self.files=sorted((p for p in items if (not self.only or p.name in self.favs)),key=lambda p:(self.data.get('recent',[self.data.get('last')]).index(p.name) if p.name in self.data.get('recent',[self.data.get('last')]) else 999,p.name.lower()))
        if self.page!=4:self.pos=0
        self.draw()
    def save(self):
        self.data['favorites']=sorted(self.favs)
        tmp=CONF/'library.tmp';tmp.write_text(json.dumps(self.data));tmp.replace(CONF/'library.json')
    def open_table(self):
        self.page=7;self.table_version=-1;self.table_qr=None
        url=self.api.table_url()
        if url:
            import qrcode
            raw=qrcode.make(url,box_size=5,border=4).get_image()
            scale=max(1,int(264*self.s/(raw.width/5)))
            side=raw.width//5*scale
            self.table_qr=ImageTk.PhotoImage(raw.resize((side,side),Image.Resampling.NEAREST))
        self.api.room.reset()
        self.draw()
    def poll(self):
        if self.page==7:
            snap=self.api.room.state()
            if snap['v']!=self.table_version:self.draw()
        if hasattr(self.api,'events') and not self.api.events.empty():
            k=self.api.events.get_nowait()
            if k=='l' and self.page==0:k='5'
            if self.root.grab_current() is None and (self.page==6 or k=='escape' or (self.page<2 and (k!='return' or self.files))):
                self.key(k)
        self.root.after(40,self.poll)
    def tick(self):
        if self.match or self.page==7:
            self.root.after(500,self.tick);return
        if not self.city_result.empty():
            self.city_note=self.city_result.get_nowait();self.copying=False;self.draw()
        disk=city.summary(self.api.games)
        if disk!=self.disk:
            self.disk=disk
            if self.page in (3,4,5):self.draw()
        if not self.downloads.empty():
            self.notice=self.downloads.get_nowait();self.downloading=False
            self.api.refresh_needed.set()
        if self.api.refresh_needed.is_set():self.api.refresh_needed.clear();self.refresh()
        if self.page==3 and getattr(self,'visual',None)!=boost.read():self.draw()
        self.c.itemconfig(self.info,text=self.api.status[:26]+'    '+time.strftime('%H:%M'))
        self.root.after(1000,self.tick)
    def go(self,n):
        self.page=n;self.only=False;self.refresh()
    def play(self):
        if not self.files:return self.api.import_game()
        p=self.files[self.pos];self.api.launch(p)
        if self.api.played:
            self.data['last']=p.name;self.data['recent']=([p.name]+[v for v in self.data.get('recent',[]) if v!=p.name])[:15];self.save();self.go(0)
    def favorite(self):
        if self.files:
            self.favs.symmetric_difference_update([self.files[self.pos].name]);self.save()
            if self.only:self.refresh()
            else:self.draw()
    def pick(self,n):
        if self.pos==n:return self.play()
        self.pos=n;self.draw()
    def graphics(self,k):
        try:boost.cycle({'g':'mode','t':'speed','v':'fps'}[k])
        except OSError:messagebox.showerror('PixelBoost','Cannot save settings')
        self.draw()
    def updates(self):
        if self.checking:return
        if self.downloading:
            return messagebox.showinfo('VISUTE','Finish the game download first.')
        self.checking=True;self.draw()
        result=queue.Queue()
        def worker():
            try:result.put(updater.check())
            except Exception as e:result.put(str(e))
        def finish():
            if result.empty():return self.root.after(120,finish)
            data=result.get();self.checking=False
            if self.page!=3:return
            self.draw()
            if isinstance(data,str):return messagebox.showerror('Update unavailable',data)
            if data is None:
                if not messagebox.askyesno('VISUTE','Already current. Reinstall the launcher and rerun game setup? Your saves, games and personal settings are kept.',default='no'):return
                data=updater.last_release
                if not data:return
                data=dict(data,version='reinstall-'+data['version'])
            tag=data['version']
            if messagebox.askyesno('VISUTE framework update',f"Install {tag} from GitHub?\n\nVISUTE will restart. Games and saves stay in place. Reconnect your phone afterwards. You may be asked for your password.",default='no'):
                try:(CONF/'update-request').write_text(tag+' '+data['sha256']+'\n')
                except OSError as e:return messagebox.showerror('Update unavailable',str(e))
                self.root.destroy()
        threading.Thread(target=worker,daemon=True).start()
        finish()
    def repair(self):
        if messagebox.askyesno('Setup','Repair missing packages and downloads? Internet access is required.'):
            (CONF/'repair').touch();self.root.destroy()
    def homebrew(self):self.pos=0;self.go(4)
    def get_game(self,key):
        if self.downloading:return
        if catalog.installed(self.api.games,key):
            self.notice='Already installed';self.draw();return
        self.downloading=True;self.notice='Downloading '+catalog.TITLES[key][0]+'…';self.draw()
        threading.Thread(target=lambda:self.downloads.put(catalog.install(self.api.games,key)),daemon=True).start()
    def switch_city(self):
        self.city_key='gta3' if self.city_key=='gtavc' else 'gtavc'
        self.city_note='';self.draw()
    def city_ready(self):
        try:city.validate(city.folder(self.api.games,self.city_key),self.city_key)
        except (OSError,ValueError) as e:return str(e)
        return ''
    def city_action(self):
        if self.city_ready():return self.city_install()
        self.api.play_city(self.city_key)
    def city_install(self,auto=False):
        if self.copying:return
        key=self.city_key
        title,engine,marker=city.PORTS[key]
        name=filedialog.askdirectory(title='Select classic '+title+' folder containing data and models')
        if not name:return
        src=Path(name);external=None
        try:
            city.assets(src,key)
            if auto:
                if not messagebox.askyesno('Third-party ARM64 engine','Download '+engine+' and its support files from Jai-JAP/RPi-GTA-re? Only continue if you trust this source. Your original directory stays unchanged.',default='no'):return
                self.copying=True;self.city_note='Downloading and verifying engine…';self.draw()
                def prepare():
                    try:msg=city.automatic(src,self.api.games,key)
                    except Exception as e:msg='Setup failed • '+str(e)
                    self.city_result.put(msg)
                threading.Thread(target=prepare,daemon=True).start()
                return
            try:city.lookup(src,engine)
            except ValueError:
                choice=filedialog.askopenfilename(title='Choose trusted ARM Linux '+engine+' engine')
                if not choice:return
                external=Path(choice)
            size=city.plan(src,self.api.games,key,external)
        except (ValueError,OSError) as e:return messagebox.showerror('Local install',str(e))
        if not messagebox.askyesno(title,f'Set up {size/1024**3:.2f} GiB in {city.folder(self.api.games,key)}? Use only trusted Linux engines and your own classic data.',default='no'):return
        self.copying=True;self.city_note='Installing… Keep the drive connected.';self.draw()
        def worker():
            try:msg=city.install(src,self.api.games,key,external)
            except (OSError,ValueError) as e:msg=str(e)
            self.city_result.put(msg)
        threading.Thread(target=worker,daemon=True).start()
    def city_view(self):
        key=self.city_key
        title,engine,marker=city.PORTS[key]
        missing=self.city_ready()
        self.txt(48,173,'Classic GTA   /   '+title,50)
        self.button(1080,140,465,'←   Switch game   →',self.switch_city)
        self.txt(48,265,self.disk,24,G)
        self.txt(48,355,'1    Select your classic game folder with data/'+marker+' and models/gta3.img.',26)
        self.txt(48,419,'2    A downloads '+engine+' for ARM64. Enter uses an engine you already have.',26)
        self.txt(48,485,'Keep all original audio, text and other assets. Windows EXE and Definitive Edition files are incompatible.',22,M)
        self.txt(48,553,str(city.folder(self.api.games,key)),21,M,limit=1480)
        self.txt(48,627,self.city_note or missing or 'Ready to launch',24,G,limit=1480)
        self.button(45,717,620,'Enter   Install from folder' if missing else 'Enter   Launch '+title,self.city_action,True)
        self.button(694,717,420,'A   Get ARM64 engine',lambda:self.city_install(True))
        self.button(1140,717,406,'P   Pair phone',self.api.pair)
        self.txt(48,852,'Esc   Home     /     Left or right   Switch between GTA III and Vice City',22,M)
    def store_view(self):
        self.txt(44,156,'Free games',51)
        page=self.pos//9
        rows=catalog.listing(self.api.games)
        self.txt(46,219,self.disk,22,G)
        self.button(748,159,365,'E   Red Blood',lambda:self.key('e'))
        self.button(1150,159,350,f'Next   /   {page+1} of {(len(rows)+8)//9}   →',lambda:self.key('next'))
        for n,item in enumerate(rows[page*9:page*9+9]):
            x=43+n%3*509;y=270+n//3*136
            self.rect(x,y,488,118,P,G if n==self.pos%9 else '#444859')
            self.txt(x+21,y+38,item['name'],23,W,limit=452)
            self.txt(x+21,y+82,item['system']+'    /    '+('Installed' if item['installed'] else '↓ Install free'),20,M if item['installed'] else G)
            self.hits.append((x,y,488,118,lambda k=item['id']:self.get_game(k)))
        self.txt(44,731,self.notice,25,W,limit=1460)
        self.txt(44,844,'Arrows   Browse     PgDn   Next page     Enter   Install     Esc   Home',22,M)
        self.button(1200,808,350,'L   Library',lambda:self.go(1),True)
    def game_action(self,n):
        self.pick_game=n
        if n<2:
            self.match=arcade.Game(self,(arcade.Race,arcade.Chase)[n])
        elif n==2:self.api.play_psp_gta()
        elif n==3:self.go(5)
        elif n==4:self.key('e')
        else:self.homebrew()
    def playroom(self):
        self.txt(55,162,'Play now',53)
        self.txt(55,221,'P   Pair phone     /     6   Four-player Ludo',23,M)
        self.button(1110,142,420,'6   Ludo',self.open_table,True)
        entries=[
            ('Dusk Circuit','CAR RACING   •   INCLUDED','Beat your rival through 1.5 km of traffic.'),
            ('Chase 30','CRICKET   •   INCLUDED','Two overs. Three wickets. Score 30.'),
            ('GTA • PSP','PPSSPP   /   OWN COPY','Import or play your GTA PSP game.'),
            ('GTA III / Vice City','CLASSIC   /   OWN COPY','Set up your local files and ARM engine.'),
            ('Red Blood','DOWNLOAD   /   HTTPS','Install a game from a trusted link or ZIP.'),
            ('Free games','HOMEBREW   /   CATALOG','Download games to play offline.')]
        for i,(title,tag,detail) in enumerate(entries):
            x=52+760*(i%2);y=269+177*(i//2)
            self.rect(x,y,730,155,P,G if self.pick_game==i else '#484745')
            self.txt(x+28,y+32,tag,18,'#87dfc1' if i<2 else G)
            self.txt(x+28,y+76,title,32)
            self.txt(x+28,y+123,detail,21,M)
            self.hits.append((x,y,730,155,lambda i=i:self.game_action(i)))
        self.txt(55,844,'Arrows   Select       Enter / A   Open       E   Download link       I   Import file       Esc / B   Back',22,M)
    def key(self,k):
        if self.copying:return
        if self.match:return self.match.key(k)
        if self.page==7:
            if k=='escape':
                self.api.room.reset(False);self.table_qr=None;self.go(0)
            elif k=='r' and messagebox.askyesno('Ludo','Restart this match?',default='no'):self.api.room.reset()
            return
        if k=='6':return self.open_table()
        if k=='5' or (k=='up' and self.page==0 and not self.files):return self.go(6)
        if self.page==6:
            if k in ('return','kp_enter'):return self.game_action(self.pick_game)
            if k in ('left','right','up','down'):
                self.pick_game=(self.pick_game+dict(left=-1,right=1,up=-2,down=2)[k])%6
                return self.draw()
        if k=='e':return redblood.open_reader(self.root,self.homebrew,self.api.games,self.api.refresh_needed)
        if k=='j' and self.page==2:
            flag=CONF/'use-vbam'
            if flag.exists():flag.unlink()
            elif gaming.core('vbam'):flag.touch()
            else:return messagebox.showinfo('VBA-M','Core unavailable. Select GBA and rerun setup. mGBA remains available.')
            return self.draw()
        if k=='c':return self.go(5)
        if self.page==5 and k=='a':return self.city_install(True)
        if self.page==5 and k in ('left','right'):return self.switch_city()
        if k=='u':
            if self.page!=3:self.go(3)
            return self.updates()
        if k=='d':return self.report()
        if k=='k' and self.page==3:
            flag=CONF/'use-duckstation'
            if flag.exists():flag.unlink()
            else:flag.touch()
            return self.draw()
        if self.page==5 and k in ('return','kp_enter'):
            return self.city_action()
        if k=='tab':return self.go((self.page+1)%4)
        if k=='escape':return self.go(0)
        if k in ('1','2','3','4'):return self.go(int(k)-1)
        if k=='p':return self.api.pair()
        if k=='i':return self.api.import_game()
        if k=='l':return self.go(1)
        if k=='w':return self.api.hotspot()
        if k=='b':return self.homebrew()
        if k=='q':return self.root.destroy()
        if self.page in (5,6):return
        if self.page==4:
            if k in ('next','prior'):
                self.pos=((self.pos//9+(1 if k=='next' else -1))%((len(catalog.TITLES)+8)//9))*9;return self.draw()
            if k in ('return','kp_enter'):return self.get_game(list(catalog.TITLES)[self.pos])
            self.pos=(self.pos+dict(left=-1,right=1,up=-3,down=3).get(k,0))%len(catalog.TITLES)
            return self.draw()
        if self.page==3:
            if k in ('g','t','v'):return self.graphics(k)
            return {'a':self.repair,'r':self.refresh}.get(k,lambda:None)()
        if self.page==2:
            if k in ('return','a'):return self.repair()
            return
        if k=='h':return self.favorite()
        if k=='f':self.only=not self.only;return self.refresh()
        if k in ('return','kp_enter'):return self.play()
        if self.files:
            step=5 if self.page else 1
            delta=dict(left=-1,right=1,up=-step,down=step).get(k,0)
            if not delta:return
            self.pos=(self.pos+delta)%len(self.files)
            if self.page==0 and self.root.winfo_width()>1:
                if self.motion:self.root.after_cancel(self.motion)
                self.offset=52*delta
                self.draw();self.motion=self.root.after(40,self.settle);return
            self.draw()
    def settle(self):
        self.offset=0;self.motion=0
        if not self.match:self.draw()
    def cover(self,p):
        return next((a for a in (p.with_suffix(ext) for ext in ['.jpg','.png','.webp','.jpeg']) if a.is_file()),None)
    def shelf(self,p):
        self.txt(87,198,'V I S U T E     /     L O C A L   P L A Y',18,G)
        self.txt(82,302,'Ready to play?',80,W,limit=786)
        self.txt(88,386,'One console. Up to four phones.',28,M)
        self.button(88,458,318,'5    Play now',lambda:self.go(6),True)
        self.button(432,458,315,'P    Pair phone',self.api.pair)
        self.button(88,548,659,'6    Ludo      /      Four players',self.open_table)
        for n,(label,detail,fn) in enumerate([('Library','Your games',lambda:self.go(1)),('Classic GTA','Local setup',lambda:self.go(5)),('Red Blood','Downloads',lambda:self.key('e'))]):
            x=45+n*502
            self.txt(x+170,698,label,31)
            self.txt(x+170,742,detail,22,M)
            self.hits.append((x,651,499,133,fn))
        self.txt(50,840,self.disk.split('/')[-1].strip(),23,G)
        if p:self.txt(800,840,'Enter    '+p.stem,19,M,'center',limit=620)
    def report(self):
        path=CONF/'verification.txt'
        w=tk.Toplevel(self.root);w.title('System verification')
        box=tk.Text(w,width=86,height=23,wrap='word',bg=BG,fg=G,font=('DejaVu Sans Mono',12))
        box.pack(fill='both',expand=True)
        box.insert('end',path.read_text(errors='replace') if path.exists() else 'Checks run at graphical startup.')
        box.configure(state='disabled');box.focus_set();w.bind('<Escape>',lambda e:w.destroy());w.grab_set()
    def draw(self):
        if self.page==7:
            snap=self.api.room.state();self.table_version=snap['v']
            return ludo.board(self,snap,self.table_qr)
        self.clear()
        p=self.files[self.pos] if self.files and self.page<2 else None
        if self.page==0:self.shelf(p)
        self.brand()
        for n,t in enumerate(['Home','Library','Emulators','Settings']):
            x=465+n*193
            self.txt(x,47,t,25,G if self.page==n else W)
            if self.page==n:self.rect(x,76,90,5,G,r=1)
            self.hits.append((x,14,170,65,lambda n=n:self.go(n)))
        self.info=self.txt(1555,47,self.api.status[:26]+'    '+time.strftime('%H:%M'),20,W,'e')
        if self.page==6:return self.playroom()
        if self.page==5:return self.city_view()
        if self.page==4:return self.store_view()
        if self.page==0:
            self.txt(1550,840,'B   Free games      I   Import      U   Update',20,W,'e')
            return
        if self.page==1:
            y=156
            self.txt(43,y,'Favorites' if self.only else 'Your games',36)
            self.txt(1554,y,f'{self.pos+1 if p else 0}  /  {len(self.files)}',23,W,'e')
            count=15 if self.page else 5
            off=self.pos//count*count
            for n,item in enumerate(self.files[off:off+count]):
                x=38+n%5*307;top=y+47+n//5*198
                selected=n+off==self.pos
                self.rect(x,top,288,184,P,G if selected else '#474752')
                cover=self.cover(item)
                if not cover or not self.pic(x+8,top+8,272,120,cover):
                    idx={'gba':0,'nes':1,'gb':2,'gbc':2,'sfc':3,'smc':3,'n64':4,'v64':4,'z64':4,'iso':5,'pbp':5,'cso':5}.get(item.suffix[1:].lower(),-1)
                    if idx>=0:self.pic(x+75,top+7,138,119,i=idx)
                    else:self.txt(x+144,top+68,'> '+item.suffix[1:].upper(),30,G,'center')
                self.txt(x+13,top+155,('♥ ' if item.name in self.favs else '')+item.stem,20,G if selected else W,limit=260)
                self.hits.append((x,top,288,184,lambda n=n:self.pick(n+off)))
            if not p:
                self.rect(40,y+50,1518,167,P)
                self.txt(72,y+106,'No favorites yet' if self.only else 'Add your first game',31)
                self.txt(72,y+164,'Press F to return to all games.' if self.only else 'Choose Import, or press P and scan the pairing code. Tap Games on your phone.',23,M)
            self.txt(44,854,'← →  Browse     Enter  Play     H  Favorite     F  Filter     Tab  Menu',21,M)
            self.button(1035,822,250,'P   Pair phone',self.api.pair)
            self.button(1304,822,246,'I   Import',self.api.import_game)
        elif self.page==2:
            self.txt(42,171,'Emulators',50)
            self.txt(43,236,'D   View diagnostic report     /     Enter   Repair packages and missing files',23,M)
            self.tiles([(name,engine,key,-1) for key,(name,engine,_) in gaming.M['systems'].items() if key!='ports'],-1,None,lambda n:self.report())
            self.txt(45,842,'J   GBA engine   /   '+('VBA-M' if (CONF/'use-vbam').exists() else 'mGBA'),23,M)
            self.button(1150,808,395,'Enter   Open setup',self.repair,True)
        else:
            self.txt(44,164,'Console settings',54)
            self.txt(44,239,board()+'    •    Game drive    /    '+self.disk,22,M,limit=1500)
            self.visual=boost.read()
            self.button(45,305,690,'G   PixelBoost   /   '+self.visual['mode'],lambda:self.graphics('g'),True)
            self.button(790,305,690,'T   Fast-forward limit   /   '+str(self.visual['speed'])+'×',lambda:self.graphics('t'))
            self.txt(45,405,'Applies next launch   •   Hold ▶▶ to speed up   •   PSP uses its own speed settings',21,M)
            for n,(t,f) in enumerate([('P   Pair phone',self.api.pair),('W   Toggle hotspot',self.api.hotspot),('I   Import game',self.api.import_game),('B   Free games',self.homebrew),('A   Run setup',self.repair),('R   Refresh library',self.refresh),('V   RetroArch FPS   /   '+('On' if self.visual['fps'] else 'Off'),lambda:self.graphics('v')),('Q   Exit to shell',self.root.destroy)]):
                self.button(45+n%2*745,455+n//2*90,690,t,f)
            self.button(45,812,690,'D   Diagnostics     /     K   PS1 • '+('DuckStation' if (CONF/'use-duckstation').exists() else 'RetroArch'),self.report)
            self.button(790,812,690,'Checking GitHub…' if self.checking else 'U   Check for updates',self.updates,True)
