"""Authoritative four-seat Ludo. All moves are checked on the console."""
import secrets,time,threading
COLORS=('#ff747c','#54dfae','#ffd16e','#76abff')
NAMES=('Rose','Jade','Amber','Sky')
SAFE={0,8,13,21,26,34,39,47}
def rotate(p,i):
    x,y=p
    for _ in range(i):x,y=14-y,x
    return x,y
QUARTER=[(x,6) for x in range(1,6)]+[(6,y) for y in range(5,-1,-1)]+[(7,0),(8,0)]
TRACK=[rotate(p,i) for i in range(4) for p in QUARTER]
def spot(i,j,d):
    if d<0:return rotate((1+3*(j%2),1+3*(j//2)),i)
    if d>50:return rotate((d-50,7),i)
    return TRACK[(13*i+d)%52]

class Room:
    def __init__(self):
        self.lock=threading.RLock()
        self.online=[False]*4;self.version=0;self.active=False
        self.reset(False)
    def reset(self,active=True):
        with self.lock:
            self.active=active;self.turn=0;self.die=0;self.last=0;self.winner=None
            self.pieces=[[-1]*4 for _ in range(4)]
            self.until=0;self.note='Roll a six to enter';self.version+=1
    def connect(self,i,online):
        with self.lock:
            self.online[i]=online;self.version+=1
    def legal(self):
        return [n for n,d in enumerate(self.pieces[self.turn]) if self.die and
                ((d<0 and self.die==6) or (d>=0 and d+self.die<=56))]
    def advance(self,again=False):
        if not again:self.turn=(self.turn+1)%4
        self.die=0;self.until=0;self.version+=1
    def settle(self):
        if self.until and time.monotonic()>=self.until and all(self.online):
            self.until=0;self.version+=1
            if not self.legal():
                self.note=f'{NAMES[self.turn]} rolled {self.die} • no move'
                self.advance()
            else:self.note='Choose a token on your phone'
    def state(self):
        with self.lock:
            self.settle()
            return dict(active=self.active,v=self.version,online=self.online[:],turn=self.turn,
                die=self.die,last=self.last,rolling=bool(self.until),winner=self.winner,
                legal=self.legal() if not self.until else [],note=self.note,pieces=[r[:] for r in self.pieces])
    def action(self,player,rev,cmd):
        with self.lock:
            self.settle()
            if (not self.active or not all(self.online) or self.winner is not None or
                    player!=self.turn or rev!=self.version or self.until):return False
            if cmd=='roll' and not self.die:
                self.last=self.die=secrets.randbelow(6)+1
                self.until=time.monotonic()+1.15;self.note=NAMES[player]+' rolled '+str(self.die)
                self.version+=1;return True
            if cmd not in ('0','1','2','3') or int(cmd) not in self.legal():return False
            j=int(cmd);row=self.pieces[player];d=row[j]
            row[j]=0 if d<0 else d+self.die
            dest=(13*player+row[j])%52
            captured=0
            if row[j]<=50 and dest not in SAFE:
                for i,others in enumerate(self.pieces):
                    if i==player:continue
                    for n,p in enumerate(others):
                        if 0<=p<=50 and (p+13*i)%52==dest:
                            others[n]=-1;captured+=1
            self.note=f'{NAMES[player]} moved token {j+1}'
            if captured:self.note+=' • capture'
            if min(row)==56:self.winner=player;self.note=NAMES[player]+' wins!'
            self.advance(self.die==6 or bool(captured) or self.winner is not None)
            return True

def board(screen,state,qr=None):
    s=screen
    s.clear()
    txt=s.txt
    txt(70,72,'V I S U T E     /     L U D O',26,'#efd9b7')
    online=state['online'];turn=state['turn'];winner=state['winner']
    ready=all(online)
    title=(NAMES[winner]+' wins!' if winner is not None else
           NAMES[turn]+' to play' if ready else f'{sum(online)} of 4 joined')
    txt(68,160,title,52,limit=620)
    txt(70,227,state['note'] if ready else 'Scan the same QR on four phones.',24,'#c9c2ba',limit=610)
    for i,col in enumerate(COLORS):
        y=305+i*61
        txt(72,y,f'P{i+1}    {NAMES[i]}',26,col)
        txt(354,y,('Your turn' if ready and i==turn and winner is None else
            str(state['pieces'][i].count(56))+' / 4 home' if ready else 'Connected' if online[i] else 'Waiting'),22)
    if not ready:
        if qr:
            s.c.create_image(205*s.s,679*s.s,image=qr)
            txt(370,646,'Same Wi-Fi or hotspot',21)
            txt(370,691,'Keep the page open',20,'#cac6bc')
        else:txt(70,638,'Connect Wi-Fi or use W from Home',23)
    else:
        txt(70,635,'⚀⚁⚂⚃⚄⚅'[state['last']-1] if state['last'] else '–',105,COLORS[turn])
        txt(215,610,'Roll on your phone' if not state['die'] else 'Follow your phone',25)
        txt(215,657,'Six or capture earns a bonus roll',20,'#c9c2ba')
        txt(70,746,'Stars are safe. Finish with an exact roll.',21)
    txt(70,851,'Esc   Leave table     /     R   Restart',21,'#c9c2ba')
    def xy(x,y):return 768+x*50,100+y*50
    def circle(x,y,r,c):
        s.c.create_oval(*[v*s.s for v in (x-r,y-r,x+r,y+r)],fill=c,outline='')
    s.rect(722,53,794,794,'#232326',r=38)
    for i,col in enumerate(COLORS):
        a,b=rotate((2.5,2.5),i);x,y=xy(a,b)
        s.rect(x-141,y-141,282,282,col,r=34)
        s.rect(x-108,y-108,216,216,'#25242a',r=29)
        for j in range(4):circle(*xy(*spot(i,j,-1)),21,'#414045')
        for n in range(51,57):
            x,y=xy(*spot(i,0,n));s.rect(x-23,y-23,46,46,col,r=8)
    for k,pt in enumerate(TRACK):
        x,y=xy(*pt);s.rect(x-23,y-23,46,46,COLORS[k//13] if k%13==0 else '#e6e0d8',r=8)
        if k in SAFE:txt(x,y,'★',25,'#373034','center')
    txt(*xy(7,7),'V',26,'#efd9b7','center')
    cells={}
    for i,row in enumerate(state['pieces']):
        for j,d in enumerate(row):cells.setdefault(spot(i,j,d),[]).append((i,j))
    for pt,group in cells.items():
        x,y=xy(*pt);n=len(group);side=1 if n==1 else 2 if n<=4 else 3 if n<=9 else 4
        r=21/side
        for idx,(i,j) in enumerate(group):
            a=x+(idx%side-(side-1)/2)*46/side;b=y+(idx//side-(side-1)/2)*46/side
            circle(a,b,r+1,'#14141a');circle(a,b,r-2,COLORS[i])
            if side<=2:txt(a,b,str(j+1),int(r),'#131319','center',style='bold')
