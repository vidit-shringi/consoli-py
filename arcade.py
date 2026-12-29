"""Two offline, original VISUTE games. Fixed logical canvas, no asset downloads."""
from math import sin,cos,pi
import random,time

class Race:
    def __init__(self):
        self.lane=1; self.metres=0; self.speed=29; self.elapsed=0
        self.ai=0; self.hit=0; self.done=''; self.last=0
        self.cars=[[80+i*66,random.randrange(3),random.randrange(3)] for i in range(5)]
    def key(self,k):
        self.lane=max(0,min(2,self.lane+{'left':-1,'right':1}.get(k,0)))
        if k in ('return','up','space') and not self.hit:self.speed=min(65,self.speed+9)
        if k=='down':self.speed=max(14,self.speed-18)
    def step(self,dt):
        if self.done:return
        self.elapsed+=dt;self.hit=max(0,self.hit-dt)
        self.speed=max(29,self.speed-5*dt) if self.speed>=29 else min(29,self.speed+13*dt)
        self.metres+=dt*self.speed;self.ai+=dt*41
        for car in self.cars:
            car[0]-=(self.speed-13)*dt
            if abs(car[0])<5 and car[1]==self.lane and not self.hit:
                self.speed=14;self.hit=.85;car[0]=-24
            if car[0]<-18:
                car[:]=[max(c[0] for c in self.cars)+random.randint(47,78),random.randrange(3),random.randrange(3)]
        if max(self.ai,self.metres)>=1500:self.done='First place' if self.metres>=self.ai else 'Second place'
class Chase:
    def __init__(self):
        self.runs=self.out=self.balls=0;self.done='';self.message='';self.new()
    def new(self):
        self.t=0;self.duration=random.uniform(1.15,1.8);self.result=None
    def key(self,k):
        if self.result is not None or self.done or k not in ('return','space','left','right'):return
        gap=abs(self.t-self.duration)
        power=k=='right'
        score=(6 if gap<.08 else 2 if gap<.16 else -1) if power else (4 if gap<.11 else 2 if gap<.19 else 1 if gap<.26 else -1)
        self.resolve(score)
    def resolve(self,score):
        self.result=score;self.at=self.t;self.balls+=1
        self.runs+=max(0,score);self.out+=int(score<0)
        self.message='OUT' if score<0 else ('SIX!' if score==6 else '+'+str(score))
    def step(self,dt):
        if self.done:return
        self.t+=dt
        if self.result is None and self.t>self.duration+.26:self.resolve(-1)
        if self.result is not None and self.t-self.at>.86:
            if self.runs>=30:self.done='Chase won'
            elif self.balls==12 or self.out>=3:self.done='Chase lost'
            else:self.new()

class Game:
    def __init__(self,screen,kind):
        self.screen=screen;self.kind=kind;self.running=False;self.task=None
        self.model=kind();self.last=time.monotonic()
        self.c=screen.c;self.s=screen.s
        screen.hits=[];self.draw()
    def key(self,k):
        if k=='escape':
            if self.task is not None:self.screen.root.after_cancel(self.task)
            self.screen.match=None;self.screen.go(6);return
        if not self.running:
            if k not in ('return','space','kp_enter'):return
            self.model=self.kind();self.running=True;self.last=time.monotonic();self.tick();return
        self.model.key('return' if k=='kp_enter' else k)
    def tick(self):
        now=time.monotonic();self.model.step(min(.09,now-self.last));self.last=now
        self.draw()
        if self.model.done:self.running=False;self.task=None
        else:self.task=self.screen.root.after(32,self.tick)
    def shape(self,fn,col,*coords):
        fn(*[v*self.s for v in coords],fill=col,outline='')
    def rect(self,*a):self.shape(self.c.create_rectangle,*a)
    def poly(self,*a):self.shape(self.c.create_polygon,*a)
    def dot(self,x,y,r,c):self.shape(self.c.create_oval,c,x-r,y-r,x+r,y+r)
    def text(self,x,y,t,size=28,color='#fff5df'):
        self.screen.txt(x,y,t,size,color,'center')
    def draw(self):
        self.c.delete('all')
        if self.kind==Race:self.road()
        else:self.pitch()
        if self.model.done or not self.running:
            self.screen.rect(345,304,910,218,'#11161f','#e1c48c',25)
            self.text(800,378,self.model.done or ('Dusk Circuit' if self.kind==Race else 'Chase 30'),56)
            self.text(800,469,'Enter / A    '+('Race again' if self.model.done and self.kind==Race else 'Play again' if self.model.done else 'Start')+'       Esc / B    Back',26)
    def car(self,x,y,z,col):
        def box(c,a,b,w,h):self.rect(c,x+a*z,y+b*z,x+(a+w)*z,y+(b+h)*z)
        box('#131421',-100,-22,200,30)
        box(col,-87,-59,174,49);box(col,-60,-87,120,35)
        box('#192337',-49,-81,98,23);box('#332038',-82,-44,164,18)
        for u in [-76,37]:box('#ff6c4f',u,-41,39,11)
        box('#fff0c4',-18,-28,36,10)
    def road(self):
        m=self.model
        for i in range(24):self.rect('#%02x%02x%02x'%(44+i*8,30+i*3,86+i),0,100+i*8,1600,109+i*8)
        self.dot(1060,236,86,'#ffca83')
        for i in range(12):
            x=i*160-100
            self.poly('#403254',x-130,285,x,180+60*sin(i*3.7),x+170,285)
        self.rect('#392949',0,276,1600,830)
        self.poly('#262938',706,276,894,276,1500,830,100,830)
        for i in range(21):
            t=((i+m.metres/7)%21)/21
            y=276+554*t*t;w=94+606*t*t
            for a in (-1,1):
                x=800+a*w
                self.rect('#e8896f',x-13*t,y,x+13*t,y+18*t)
                x=800+a*w/3
                self.rect('#eee8d4',x-5*t,y,x+5*t,y+22*t)
        def vehicle(d,lane,c):
            t=1-d/245
            if 0<t<1.08:
                self.car(800+(lane-1)*(60+310*t*t),276+454*t*t,.12+.97*t*t,c)
        for d,l,c in sorted(m.cars,reverse=True):vehicle(d,l,('#e7bc71','#5d96db','#d55266')[c])
        vehicle(0,m.lane,'#ff675b' if m.hit else '#5ee6cb')
        self.rect('#101522',0,0,1600,104)
        self.text(185,54,'DUSK CIRCUIT',30)
        self.text(580,54,f'{int(m.metres)} / 1500 m')
        self.text(980,54,f'{int(m.speed*3.6)} km/h')
        self.text(1370,54,f'Rival  {int(m.ai)} m')
        self.rect('#101522',0,830,1600,900)
        self.text(800,865,'←  →   Change lane       A / Space   Accelerate repeatedly       ↓   Brake       B / Esc   Exit',23)
    def pitch(self):
        m=self.model
        self.rect('#12483e',0,0,1600,900)
        for i in range(9):self.rect('#165246',0,120+i*80,1600,160+i*80)
        self.poly('#c9a673',676,190,924,190,1090,806,510,806)
        self.rect('#fff0c4',550,655,1050,662)
        for x in (771,800,829):self.rect('#f7d79b',x,701,x+9,787)
        self.rect('#fff6d3',766,696,843,704)
        self.rect('#152f31',0,0,1600,112)
        self.text(240,56,'CHASE 30   /   CRICKET',29)
        self.text(760,56,f'{m.runs} / {m.out}     •     {m.balls} of 12 balls',32)
        self.text(1320,56,f'Need {max(0,30-m.runs)} runs')
        self.rect('#14302d',165,220,226,766)
        self.rect('#61e9af',165,625,226,688)
        t=m.t/m.duration
        self.rect('#fff5d8',146,206+450*t,245,216+450*t)
        self.text(358,655,'HIT NOW',26)
        x=800;y=209+450*t
        if m.result is not None:
            q=(m.t-m.at)/.86
            if m.result>0:x+=540*q;y=660-1400*q+900*q*q
            self.text(1310,385,m.message,68)
        self.dot(x,y,11+9*min(t,1),'#ac2036')
        self.dot(x-4,y-4,4,'#ffb7a2')
        if m.result is not None:self.poly('#ffe4ad',920,660,938,683,751,636,765,591)
        else:self.poly('#ffe4ad',935,701,975,698,950,520,900,530)
        self.rect('#152f31',0,824,1600,900)
        self.text(800,862,'Time the green band    •    A / Space   Drive      →   Loft for six      3 wickets      B / Esc   Exit',23)
