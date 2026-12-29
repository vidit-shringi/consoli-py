"""Red Blood: fixed HTTPS catalog reader. No web engine or persistent profile."""
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
import urllib.request as web
import re,queue,threading
import tkinter as tk
import webseed

SITES={
 'VisualBoyAdvance': 'https://visualboyadvance.org/gba-roms/',
 'ROMSGames': 'https://www.romsgames.net/',
 'Push Square · PSP':'https://www.pushsquare.com/games/browse?system=psp',
 'VBA-M project':'https://www.visualboyadvance-m.org/',
}
class NoRedirect(web.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
class Titles(HTMLParser):
    def __init__(self,url):
        super().__init__()
        self.url=url;self.rows=[];self.label=None
    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        self.label=None
        try:
            link=urlsplit(urljoin(self.url,dict(attrs).get('href') or ''))
            if link.scheme!='https' or link.netloc!=urlsplit(self.url).netloc or link.query or link.fragment:return
            if re.search(r'advert|sponsor|tracking|privacy|/ads/|login|affiliate|redirect|cookie|subscribe|casino',link.path,re.I):return
            if link.path=='/' or link.path.endswith(('.zip','.exe','.apk','.iso','.gba','.7z')):return
            self.label=[]
        except ValueError:pass
    def handle_data(self,data):
        if self.label is not None:self.label.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.label is not None:
            label=' '.join(''.join(self.label).split())[:90]
            self.label=None
            if len(label)>2 and label not in self.rows and not re.search(r'download|sponsor|advert|cookie|casino|sign in|subscribe',label,re.I):
                self.rows.append(label)
def read(site):
    url=SITES[site]
    req=web.Request(url,headers={'User-Agent':'RedBlood/1.0','DNT':'1','Sec-GPC':'1','Accept':'text/html'})
    with web.build_opener(NoRedirect).open(req,timeout=10) as r:
        if r.status!=200 or r.geturl()!=url or r.headers.get_content_type()!='text/html':raise ValueError()
        body=r.read(2_000_000)
    doc=Titles(url);doc.feed(body.decode('utf-8','replace'))
    return doc.rows[:250]

import os,shutil,tempfile,zipfile,stat,struct
from pathlib import Path
from urllib.parse import unquote
from tkinter import filedialog,messagebox

MIB=1024**2
MAX=2048*MIB
RESERVE=1024*MIB
FORMATS={'.gba':32*MIB,'.gb':8*MIB,'.gbc':8*MIB,'.nes':8*MIB,'.iso':MAX,'.cso':MAX,'.pbp':MAX}

def check_url(url):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username is not None or u.fragment or u.port not in (None,443):
        raise ValueError('Use a direct HTTPS game link without login details.')
    return filename(unquote(u.path.split('/')[-1]))

def filename(name):
    if not name or name.startswith('.') or len(name.encode())>180 or not name.isprintable() or '/' in name or chr(92) in name:
        raise ValueError('Use a simple filename with the game extension.')
    if Path(name).suffix.lower() not in (*FORMATS,'.zip'):
        raise ValueError('Use GBA, GB, GBC, NES, PSP ISO, CSO, PBP or a single-game ZIP.')
    return name

def validate(f,ext):
    f.seek(0);h=f.read(512)
    if h.startswith((b'MZ',b'\x7fELF')):raise ValueError('Desktop executable detected. Use a console game.')
    ok=False
    if ext=='.iso':
        f.seek(32768);pvd=f.read(2048)
        if pvd[:7]==b'\x01CD001\x01' and len(pvd)==2048:
            sector=int.from_bytes(pvd[158:162],'little')
            length=int.from_bytes(pvd[166:170],'little')
            f.seek(sector*2048);directory=f.read(min(length,MIB))
            ok=b'PSP_GAME' in directory and b'UMD_DATA.BIN' in directory
    elif ext=='.cso':ok=h[:4]==b'CISO' and int.from_bytes(h[16:20],'little')==2048
    elif ext=='.pbp':
        if h[:4]==b'\x00PBP' and len(h)>=40:
            offsets=struct.unpack_from('<8I',h,8)
            ok=40<=offsets[0] and sorted(offsets)==list(offsets) and offsets[-1]<=f.seek(0,2)
    elif ext=='.gba':ok=len(h)==512 and h[178]==150 and (sum(h[160:190])+25)%256==0
    elif ext in ('.gb','.gbc'):ok=h[260:264]==bytes.fromhex('ceed6666') and (sum(h[308:334])+25)%256==0
    elif ext=='.nes':ok=h[:4]==b'NES\x1a' and f.seek(0,2)>=16400
    if not ok:raise ValueError('Invalid game header. Windows Vice City cannot run in PPSSPP.')

def copy(src,dst,limit,expected,notify,stop):
    def space():return shutil.disk_usage(Path(dst.name).parent).free-RESERVE
    if expected is not None and (expected<1 or expected>limit or expected>space()):
        raise ValueError('File too large or low storage. Keep 1 GiB free.')
    n=0
    while True:
        if stop.is_set():raise ValueError('Cancelled.')
        chunk=src.read(256*1024)
        if not chunk:break
        n+=len(chunk)
        if n>limit or len(chunk)>space():raise ValueError('Size or storage limit reached.')
        dst.write(chunk)
        if n%MIB==0:notify(f'{n//MIB} MiB transferred')
    if not n or expected is not None and n!=expected:raise ValueError('Incomplete download.')
    dst.flush();dst.seek(0)

def install(src,name,games,length,notify,stop):
    name=filename(name);ext=Path(name).suffix.lower()
    with tempfile.TemporaryDirectory(dir=games,prefix='.red-') as d:
        target=Path(d)/'payload'
        with target.open('w+b') as f:copy(src,f,FORMATS.get(ext,MAX),length,notify,stop)
        if ext=='.zip':
            # Bound the central directory before ZipFile allocates its member list.
            with target.open('rb') as raw:
                if raw.read(4)!=b'PK\x03\x04' or raw.seek(0,2)<22:raise ValueError('Invalid ZIP.')
                raw.seek(-22,2);end=raw.read(22)
                if end[:4]!=b'PK\x05\x06' or int.from_bytes(end[10:12],'little')>128 or int.from_bytes(end[12:16],'little')>128*1024:
                    raise ValueError('Use a simple ZIP without comments or ZIP64.')
            with zipfile.ZipFile(target) as z:
                games_in_zip=[]
                for entry in z.infolist():
                    p=Path(entry.filename)
                    if entry.flag_bits&1 or p.is_absolute() or '..' in p.parts or chr(92) in entry.filename or stat.S_ISLNK(entry.external_attr>>16):
                        raise ValueError('Unsafe or encrypted ZIP entry.')
                    if entry.is_dir():continue
                    if p.suffix.lower() in FORMATS:games_in_zip.append(entry)
                    elif p.suffix.lower() not in ('.txt','.md','.png','.jpg'):
                        raise ValueError('Unsupported ZIP contents. PC installers cannot run in PPSSPP.')
                if len(games_in_zip)!=1:raise ValueError('Choose a ZIP containing one game.')
                entry=games_in_zip[0];name=filename(Path(entry.filename).name);ext=Path(name).suffix.lower()
                target=Path(d)/'game'
                with z.open(entry) as source,target.open('w+b') as f:copy(source,f,FORMATS[ext],entry.file_size,notify,stop)
        with target.open('rb') as f:validate(f,ext)
        if stop.is_set():raise ValueError('Cancelled.')
        os.link(target,games/name)
        return 'Installed  /  '+name+'    •    Esc then L to play'

def transfer(source,games,notify,stop):
    expected=None
    if isinstance(source,Path):
        if source.suffix.lower()=='.torrent':
            source=webseed.source(source,(*FORMATS,'.zip'))
        else:
            with source.open('rb') as f:return install(f,source.name,games,source.stat().st_size,notify,stop)
    if isinstance(source,tuple):source,expected=source
    name=check_url(source)
    from_archive=urlsplit(source).netloc=='archive.org' and urlsplit(source).path.startswith('/download/')
    req=web.Request(source,headers={'User-Agent':'RedBlood/1.0','DNT':'1','Sec-GPC':'1'})
    with web.build_opener(webseed.ArchiveOnly if from_archive else NoRedirect).open(req,timeout=18) as response:
        if response.status!=200 or (not from_archive and response.geturl()!=source):raise ValueError('Use the direct file link.')
        length=response.headers.get('Content-Length')
        if expected and length and int(length)!=expected:raise ValueError('Archive size does not match the torrent.')
        return install(response,name,games,expected or (int(length) if length else None),notify,stop)

def open_reader(root,downloads,games,refresh):
    win=tk.Toplevel(root);win.title('Red Blood')
    bg='#130d11';red='#fa485e';light='#fff4f2'
    win.configure(bg=bg);win.attributes('-fullscreen',True);win.grab_set();win.focus_force()
    size=max(12,root.winfo_screenwidth()//82)
    font=('DejaVu Sans',-size)
    def label(t,c=light):
        w=tk.Label(win,text=t,fg=c,bg=bg,font=font,anchor='w',wraplength=root.winfo_screenwidth()-60,justify='left')
        w.pack(fill='x',padx=28,pady=8);return w
    def row():
        w=tk.Frame(win,bg=bg);w.pack(fill='x',padx=24,pady=6);return w
    def button(w,t,fn,primary=False):
        tk.Button(w,text=t,command=fn,bg=red if primary else '#361922',fg='white',font=font,bd=0,padx=10,pady=8).pack(side='left',padx=3)
    label('◆    RED BLOOD      /      VISUTE     +     LOCAL GAMES',red)
    label('Install from a trusted HTTPS file link or select a local game, ZIP or Archive torrent.')
    field=row()
    url=tk.Entry(field,font=font,bg='#27171c',fg=light,insertbackground=red,bd=0,exportselection=False)
    url.pack(fill='x',expand=True,side='left',ipady=10,padx=4)
    actions=row()
    title=label('GBA   /   GB   /   GBC   /   NES   /   PSP ISO, CSO, PBP   /   Single-game ZIP','#ffc0bd')
    label('Reference sites    •    Text only, no automatic downloads',red)
    sites=row()
    box=tk.Listbox(win,bg='#201218',fg=light,selectbackground='#773145',font=font,bd=0,highlightthickness=0)
    box.pack(fill='both',expand=True,padx=28)
    label('No scripts, cookies or saved history. Hosts can see your IP. Esc cancels or closes.')
    results=queue.Queue();stop=threading.Event();busy=False;token=0
    def load(site):
        nonlocal token
        if busy:return
        token+=1;title.config(text='Reading '+SITES[site]);box.delete(0,'end')
        def work(n):
            try:items=read(site)
            except Exception:items=[]
            results.put((n,'list',items))
        threading.Thread(target=work,args=(token,),daemon=True).start()
    def start(local=False):
        nonlocal token,busy
        if busy:return
        if local:
            path=filedialog.askopenfilename(parent=win,title='Select a game, ZIP or Internet Archive torrent')
            if not path:return
            source=Path(path);who=source.name
            if source.suffix.lower()=='.torrent':
                try:
                    source=webseed.source(source,(*FORMATS,'.zip'))
                    who='Download via archive.org HTTPS only. No peers.\n'+check_url(source[0])+f' ({source[1]/MIB:.1f} MiB)'
                except (ValueError,OSError) as e:return title.config(text=str(e))
        else:
            source=url.get().strip()
            try:who=urlsplit(source).hostname+'  /  '+check_url(source)
            except (ValueError,TypeError):
                return title.config(text='Enter a direct HTTPS game link ending in a supported extension.')
        if not messagebox.askyesno('Install game','Import only files you trust and have permission to use.\n'+who,parent=win,default='no'):return
        token+=1;busy=True;stop.clear();url.delete(0,'end');title.config(text='Checking file…')
        def worker(n):
            try:
                msg=transfer(source,games,lambda s:results.put((n,'progress',s)),stop);refresh.set()
            except FileExistsError:msg='Already installed. Existing file kept.'
            except web.HTTPError as e:msg='HTTP '+str(e.code)+' • Check the link. Redirects are disabled.'
            except ValueError as e:msg=str(e) if type(e)==ValueError and '://' not in str(e) else 'Invalid file or link.'
            except Exception:msg='Import failed. Check connection, storage and file integrity.'
            results.put((n,'finish',msg))
        threading.Thread(target=worker,args=(token,),daemon=True).start()
    def poll():
        nonlocal busy
        while not results.empty():
            n,mode,data=results.get()
            if n!=token:continue
            if mode=='list':
                title.config(text='Reference only' if data else 'Source unavailable. Try Free games.')
                for item in data:box.insert('end','  '+item)
            else:
                if mode=='finish':busy=False
                title.config(text=data)
        win.after(120,poll)
    def close(store=False):
        if busy:stop.set();title.config(text='Cancelling…');return
        win.destroy()
        if store:downloads()
    button(field,'Install',start,True)
    button(actions,'Local file / ZIP / Torrent',lambda:start(True));button(actions,'Free games',lambda:close(True))
    button(actions,'Cancel / Close',close)
    for n,site in enumerate(SITES,1):
        button(sites,str(n)+'  '+site,lambda s=site:load(s))
        win.bind('<Alt-Key-'+str(n)+'>',lambda e,s=site:load(s))
    url.bind('<Return>',lambda e:start());win.bind('<Escape>',lambda e:close())
    win.protocol('WM_DELETE_WINDOW',close);url.focus_set();poll()
