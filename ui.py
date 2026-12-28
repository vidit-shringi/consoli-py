"""Shared TV canvas, keyboard setup wizard and VISUTE launcher."""
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from PIL import Image, ImageTk, ImageOps
import time,json,platform,subprocess,os
from functools import lru_cache
BASE=Path(__file__).resolve().parent
CONF=Path.home()/'.config/visute'
CONF.mkdir(exist_ok=True,parents=True)
G='#c0ff51'; W='#f8f9ff'; M='#b6b5c8'; BG='#090a10'; P='#181921'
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
        for x,y,w,h,fn in reversed(self.hits):
            if x<=e.x/self.s<=x+w and y<=e.y/self.s<=y+h:return fn()
    def clear(self):
        self.c.delete('all');self.refs=[];self.hits=[]
    def rect(self,x,y,w,h,color=P,border='',r=16):
        pts=[x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y]
        self.c.create_polygon(*[i*self.s for i in pts],smooth=True,fill=color,outline=border,width=max(1,4*self.s))
    def txt(self,x,y,t,size=24,col=W,anchor='w',style='bold',limit=0):
        import tkinter.font as font
        f=('DejaVu Sans',-max(9,int(size*self.s)),style)
        if limit:
            ft=font.Font(font=f)
            if ft.measure(t)>limit*self.s:
                t=t[:100]
                while t and ft.measure(t+'…')>limit*self.s:t=t[:-1]
                t+='…'
        return self.c.create_text(x*self.s,y*self.s,text=t,font=f,fill=col,anchor=anchor)
    def brand(self):
        for x in (46,75):self.c.create_polygon(*[n*self.s for n in (x,61,x+19,31,x+41,31,x+22,61)],fill=G)
        self.txt(121,46,'VISUTE',35,style='bold italic')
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
            else:self.txt(x+95,y+93,'16 BIT',36,'#b09afa','center','bold italic')
            self.txt(x+218,y+78,title.replace('GAME BOY ','GAME BOY\n'),23,limit=259)
            self.txt(x+218,y+142,name,21,M)
            if chosen is not None:self.txt(x+449,y+30,'☑' if code in chosen else '☐',31,G if code in chosen else M)
            self.hits.append((x,y,496,185,lambda n=n:fn(n)))
class Wizard(Screen):
    def __init__(self,root):
        super().__init__(root)
        self.stage=0;self.pos=0;self.chosen={'mgba','nestopia'}
        self.items=[i for i in SYSTEMS if i[2]!='psp' or platform.machine()=='aarch64' and os.sys.maxsize>2**32]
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
        self.txt(40,224,['Network connection','Check your display','Choose your emulators','Review installation'][self.stage],50)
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
                self.txt(100,379,f'{len(self.chosen)} emulators selected',34,G)
                for n,(_,name,code,_) in enumerate(i for i in self.items if i[2] in self.chosen):self.txt(100,447+31*n,name,22)
                self.txt(44,750,'Optional packages depend on availability. PPSSPP uses Flathub.',21,M)
        self.button(45,812,215,'Esc   Back',lambda:self.key('escape'))
        self.button(1195,812,365,'Install selected  →' if self.stage==3 else 'Enter   Continue  →',lambda:self.key('return'),True)
if __name__=='__main__':
    root=tk.Tk();Wizard(root);root.mainloop()

class Launcher(Screen):
    def __init__(self,root,api):
        super().__init__(root)
        self.api=api;self.data=load();self.page=0;self.pos=0;self.only=False
        self.favs=set(self.data.get('favorites',[]));self.files=[]
        self.refresh();self.tick()
    def refresh(self):
        self.files=sorted((p for p in self.api.games.iterdir() if p.is_file() and p.suffix[1:].lower() in self.api.formats and (not self.only or p.name in self.favs)),key=lambda p:(p.name!=self.data.get('last'),p.name.lower()))
        self.pos=0;self.draw()
    def save(self):
        self.data['favorites']=sorted(self.favs)
        tmp=CONF/'library.tmp';tmp.write_text(json.dumps(self.data));tmp.replace(CONF/'library.json')
    def tick(self):
        if self.api.refresh_needed.is_set():self.api.refresh_needed.clear();self.refresh()
        self.c.itemconfig(self.info,text=self.api.status[:26]+'    '+time.strftime('%H:%M'))
        self.root.after(1000,self.tick)
    def go(self,n):
        self.page=n;self.only=False;self.refresh()
    def play(self):
        if not self.files:return self.api.import_game()
        p=self.files[self.pos];self.api.launch(p)
        if self.api.played:
            self.data['last']=p.name;self.save();self.refresh()
    def favorite(self):
        if self.files:
            self.favs.symmetric_difference_update([self.files[self.pos].name]);self.save()
            if self.only:self.refresh()
            else:self.draw()
    def pick(self,n):
        if self.pos==n:return self.play()
        self.pos=n;self.draw()
    def repair(self):
        if messagebox.askyesno('Setup','Exit to the console and start the setup wizard? Internet access is required.'):
            (CONF/'repair').touch();self.root.destroy()
    def homebrew(self):self.api.qr('https://itch.io/games/free/tag-gameboy-rom','Homebrew   /   Use Games on your phone to transfer')
    def key(self,k):
        if k=='tab':return self.go((self.page+1)%4)
        if k=='escape':return self.go(0)
        if k in ('1','2','3','4'):return self.go(int(k)-1)
        if k=='p':return self.api.pair()
        if k=='i':return self.api.import_game()
        if k=='l':return self.go(1)
        if k=='w':return self.api.hotspot()
        if k=='b':return self.homebrew()
        if k=='q':return self.root.destroy()
        if self.page==3:
            return {'a':self.repair,'r':self.refresh}.get(k,lambda:None)()
        if self.page==2:
            if k in ('return','a'):return self.repair()
            return
        if k=='h':return self.favorite()
        if k=='f':self.only=not self.only;return self.refresh()
        if k in ('return','kp_enter'):return self.play()
        if self.files:
            step=5 if self.page else 1
            self.pos=(self.pos+dict(left=-1,right=1,up=-step,down=step).get(k,0))%len(self.files)
            self.draw()
    def draw(self):
        self.clear()
        p=self.files[self.pos] if self.files and self.page<2 else None
        if self.page==0:
            self.pic(0,0,1600,730,BASE/'drift.webp')
            self.c.create_rectangle(0,0,1600*self.s,730*self.s,fill='black',stipple='gray25',outline='')
            self.rect(0,0,1600,91,'#10101a',r=0)
            self.txt(45,170,'GAME LIBRARY    /    '+p.suffix[1:].upper() if p else 'WELCOME TO VISUTE',25,G)
            self.txt(42,255,p.stem.upper() if p else 'READY TO PLAY?',65,style='bold italic',limit=1100)
            self.button(45,344,285,'▶   Play' if p else '+   Import game',self.play,True)
            if p:self.button(350,344,85,'♥' if p.name in self.favs else '♡',self.favorite)
            else:self.button(350,344,240,'Pair phone',self.api.pair)
        self.brand()
        for n,t in enumerate(['Home','Library','Emulators','Settings']):
            x=333+n*188
            self.txt(x,47,t,25,G if self.page==n else W)
            if self.page==n:self.rect(x,76,90,5,G,r=1)
            self.hits.append((x,14,170,65,lambda n=n:self.go(n)))
        self.info=self.txt(1555,47,self.api.status[:26]+'    '+time.strftime('%H:%M'),20,W,'e')
        if self.page<2:
            y=506 if not self.page else 156
            self.txt(43,y,'Favorites' if self.only else 'Your games',36)
            self.txt(1554,y,f'{self.pos+1 if p else 0}  /  {len(self.files)}',23,W,'e')
            count=15 if self.page else 5
            off=self.pos//count*count
            for n,item in enumerate(self.files[off:off+count]):
                x=38+n%5*307;top=y+47+n//5*198
                selected=n+off==self.pos
                self.rect(x,top,288,184,P,G if selected else '#474752')
                cover=next((a for a in [item.with_suffix('.jpg'),item.with_suffix('.png')] if a.is_file()),None)
                if not cover or not self.pic(x+8,top+8,272,120,cover):
                    idx={'gba':0,'nes':1,'gb':2,'gbc':2,'sfc':3,'smc':3,'n64':4,'v64':4,'z64':4,'iso':5,'pbp':5,'cso':5}.get(item.suffix[1:].lower(),-1)
                    if idx>=0:self.pic(x+75,top+7,138,119,i=idx)
                    else:self.txt(x+144,top+68,'16 BIT',32,G,'center')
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
            self.txt(43,236,'Open setup to change packages. Availability depends on the board and repository.',23,M)
            self.tiles(SYSTEMS[:6],-1,None,lambda n:self.repair())
            self.txt(45,842,'Esc   Home    /    Mega Drive also available in setup',23,M)
            self.button(1150,808,395,'Enter   Open setup',self.repair,True)
        else:
            self.txt(44,164,'Console settings',54)
            self.txt(44,239,board()+'   /   '+self.api.status,22,M)
            for n,(t,f) in enumerate([('P   Pair phone',self.api.pair),('W   Toggle hotspot',self.api.hotspot),('I   Import game',self.api.import_game),('B   Browse homebrew',self.homebrew),('A   Run setup',self.repair),('R   Refresh library',self.refresh),('Q   Exit to shell',self.root.destroy)]):
                self.button(45+n%2*745,319+n//2*112,690,t,f)
            self.txt(45,842,'Esc   Home     /     Tab   Next section',23,M)
