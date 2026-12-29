"""Green Emerald: fixed HTTPS catalog reader. No web engine or persistent profile."""
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
import urllib.request as web
import re,queue,threading
import tkinter as tk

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
    req=web.Request(url,headers={'User-Agent':'GreenEmerald/1.0','DNT':'1','Sec-GPC':'1','Accept':'text/html'})
    with web.build_opener(NoRedirect).open(req,timeout=10) as r:
        if r.status!=200 or r.geturl()!=url or r.headers.get_content_type()!='text/html':raise ValueError()
        body=r.read(2_000_000)
    doc=Titles(url);doc.feed(body.decode('utf-8','replace'))
    return doc.rows[:250]

def open_reader(root,downloads):
    win=tk.Toplevel(root);win.title('Green Emerald')
    win.configure(bg='#091914');win.attributes('-fullscreen',True)
    win.grab_set();win.focus_force()
    scale=max(12,root.winfo_screenwidth()//85)
    def label(t,c='#daffef'):
        w=tk.Label(win,text=t,fg=c,bg='#091914',font=('DejaVu Sans',-scale),anchor='w')
        w.pack(fill='x',padx=28,pady=7);return w
    label('◆   GREEN EMERALD     /     Private catalog reader','#6bf0b3')
    label('1–4   Load titles only      •      B   Homebrew downloads      •      Esc   Close')
    bar=tk.Frame(win,bg='#091914');bar.pack(fill='x',padx=25)
    title=label('Choose a source. Only that website receives your request and IP address.')
    box=tk.Listbox(win,bg='#0e241e',fg='white',selectbackground='#286951',font=('DejaVu Sans',-scale),bd=0,highlightthickness=0)
    box.pack(fill='both',expand=True,padx=28)
    label('No scripts, images, cookies or saved history. Third-party listings are for reference only.')
    results=queue.Queue();current=0
    def load(site):
        nonlocal current
        current+=1
        title.config(text='Reading '+SITES[site]);box.delete(0,'end')
        def work(token):
            try:items=read(site)
            except Exception:items=[]
            results.put((token,site,items))
        threading.Thread(target=work,args=(current,),daemon=True).start()
    def poll():
        while not results.empty():
            token,site,items=results.get()
            if token!=current:continue
            title.config(text=SITES[site]+'   /   '+('Reference titles' if items else 'Unavailable or blocked. Try B for homebrew.'))
            for item in items:box.insert('end','  '+item)
            box.focus_set()
        win.after(120,poll)
    def store():
        win.destroy();downloads()
    for n,site in enumerate(SITES,1):
        tk.Button(bar,text=str(n)+'  '+site,command=lambda s=site:load(s),bg='#163d31',fg='white').pack(side='left',padx=3)
        win.bind(str(n),lambda e,s=site:load(s))
    for t,fn in [('B  Free games',store),('Esc  Close',win.destroy)]:
        tk.Button(bar,text=t,command=fn,bg='#6bf0b3').pack(side='left',padx=3)
    win.bind('<Escape>',lambda e:win.destroy());win.bind('b',lambda e:store());poll()
