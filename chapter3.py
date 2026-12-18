from dataclasses import dataclass, field
import math
from rules import mode

PLATFORMS=((0,250,510),(335,530,465),(615,820,405),(905,1115,480),(1200,1420,420),(1505,1940,505),(2020,2420,475),(2500,2900,440),(2980,3220,490),(3300,4120,490),(4200,4420,450),(4500,4840,510),(4920,5160,450),(5240,5490,490),(5570,5900,515))
KEYS=((440,1),(1010,3),(1350,4))
SEALS=((1860,5),(2340,6),(2820,7))
LASERS=((730,2,0.),(1280,4,1.8),(4285,10,.8),(5040,12,1.1),(5350,13,2.2))
END,WIDTH=5830,5900
BOSS_LEFT,BOSS_RIGHT,BOSS_MIN,BOSS_MAX,BOSS_GAP,BOSS_MELEE=3330,4090,3370,4050,112,154
CRYSTALS=(3445,3980)

def laser_active(t,off):return (t+off)%3.6<1.5

def bounds(i,t):
    a,b,h=PLATFORMS[i]
    if i==2:h+=18*math.sin(t*1.25)
    return a,b,h

@dataclass
class Foe:
    x:float; platform:int; hp:int; max_hp:int; kind:str='statue'; cd:float=1.2; wind:float=0.; face:int=-1; attack:str=''; target:float=0.; flash:float=0.; charge:float=0.; charge_hit:bool=False; move:float=0.; attack_index:int=0; pose:float=0.; recoil:float=0.

@dataclass
class Shot:
    x:float; y:float; vx:float; vy:float; damage:int; hostile:bool; life:float=1.7

@dataclass
class Chapter:
    diff:str='adventurer'; agent:int=0; max_hp:int=120; max_ammo:int=16; damage:int=27
    x:float=90.; y:float=510.; vy:float=0.; grounded:bool=True; platform:int=0; checkpoint:int=0
    time:float=0.; face:str='right'; walk:float=0.; mask:int=0; seals:int=0; artifact:bool=False
    boss_started:bool=False; restored:bool=False; done:bool=False; failed:bool=False
    hp:int=120; ammo:int=16; energy:float=100.; invuln:float=0.; shield:float=0.; shoot_cd:float=0.; melee_cd:float=0.; skill_cd:float=0.; dodge_cd:float=0.; recharge:float=0.; dash:float=0.
    escape:float|None=None; crystals:list=field(default_factory=list); crystal_phase:bool=False
    foes:list=field(default_factory=list); shots:list=field(default_factory=list); waves:list=field(default_factory=list)
    msg:str='Find three relic keys in the sealed exhibition.'; jump_latch:bool=False; kills:int=0; points:int=0; skill_flash:float=0.; effects:list=field(default_factory=list); player_attack:str=''; player_pose:float=0.; player_recoil:float=0.
    def __post_init__(self):
        self.hp=self.max_hp;self.ammo=self.max_ammo
        d=mode(self.diff)
        for x,i in ((1750,5),(2180,6),(2640,7),(2740,7)):n=round(118*d.hp);self.foes.append(Foe(x,i,n,n))
        self.boss=None
    @property
    def boss_alive(self):return self.boss is not None and self.boss.hp>0
    @property
    def ward(self):return self.crystal_phase and any(h>0 for h in self.crystals)
    @property
    def phase(self):return 3 if self.boss and self.boss.hp<=self.boss.max_hp*.30 else 2 if self.crystal_phase else 1
    def objective(self):
        if self.restored:return 'ESCAPE THE COLLAPSING MUSEUM'
        if self.boss_started:return 'Restore the Heart [E]' if not self.boss_alive else 'Destroy both ward crystals' if self.ward else f'Defeat the Keeper — phase {self.phase}'
        if self.mask!=7:return f'Recover relic keys {self.mask.bit_count()}/3 [E]'
        if self.seals<3:return f'Trial {self.seals+1}/3 — defeat guardians, then hold V + E at seal'
        if not self.artifact:return 'Recover the final fragment [E]'
        return 'Enter the Keeper’s arena'
    def right_limit(self):
        if self.mask!=7:return 1510
        if self.seals<3:return PLATFORMS[5+self.seals][1]-22
        if not self.artifact:return 3190
        if not self.restored:return BOSS_RIGHT
        return WIDTH-24
    def reset(self):
        i=self.checkpoint
        if self.boss_started and not self.restored:i=9
        if self.restored:i=9
        a,b,h=bounds(i,self.time);self.x=a+46;self.y=h;self.platform=i;self.grounded=True;self.vy=0.;self.invuln=2.;self.dash=0.;self.shots=[];self.waves=[];self.effects=[];self.jump_latch=False;self.player_recoil=0.
        if self.restored:self.x=4040
    def revive(self,hp):
        self.failed=False;self.hp=hp;self.ammo=self.max_ammo
        if self.restored:self.escape=self.escape_seconds()
        self.reset()
        if self.boss_alive:self.boss.wind=0.;self.boss.charge=0.;self.boss.cd=1.5
    def escape_seconds(self):return {'explorer':24.,'adventurer':18.,'nightmare':13.}[self.diff]
    def hurt(self,n,events,fatal=False):
        if self.failed or (not fatal and (self.invuln>0 or self.shield>0)):return
        self.hp=max(0,self.hp-max(1,round(n*mode(self.diff).damage)))
        self.invuln=.75;events.append('hurt')
        if self.boss_alive and self.platform==9:self.player_recoil=230*(1 if self.x>=self.boss.x else -1);self.effects.append(('impact',self.x,self.y-52,.30))
        if not self.hp:self.failed=True;events.append('death')
    def hit(self,foe,n,events):
        if foe.hp<=0:return
        if foe is self.boss and self.ward:return
        if foe is self.boss and not self.crystal_phase:foe.hp=max(math.ceil(foe.max_hp*.65),foe.hp-n)
        else:foe.hp=max(0,foe.hp-n)
        foe.flash=.12;events.append('hit')
        if foe is self.boss:foe.recoil=95*(1 if foe.x>=self.x else -1);self.effects.append(('impact',foe.x,bounds(9,self.time)[2]-90,.24))
        if foe is self.boss and not self.crystal_phase and foe.hp<=math.ceil(foe.max_hp*.65):
            self.crystal_phase=True;self.crystals=[round(95*mode(self.diff).hp)]*2;foe.wind=0.;foe.charge=0.;foe.cd=.8;foe.attack_index=0
            self.msg='The Keeper is shielded. Destroy both crystals!';events.append('ward')
            n=round(80*mode(self.diff).hp)
            self.foes.append(Foe(3670,9,n,n,cd=1.6))
        if foe.hp==0:
            self.kills+=1;self.points+=900 if foe is self.boss else 110;events.append('boss_defeated' if foe is self.boss else 'kill')
            if foe is self.boss:self.msg='The Keeper has fallen. Restore the Heart at the pedestal.';self.waves.clear();self.effects.append(('burst',foe.x,400,.65))
    def fire(self,aim,events,amount=1):
        if self.ammo<amount:return
        self.ammo-=amount;self.shoot_cd=.24;self.recharge=0.
        tx,ty=aim;dx=tx-self.x;dy=ty-(self.y-48);norm=max(1,math.hypot(dx,dy));dx/=norm;dy/=norm
        if abs(dx)>.1:self.face='right' if dx>0 else 'left'
        for off in ([0.] if amount==1 else [-.10,0.,.10]):self.shots.append(Shot(self.x,self.y-48,dx*730,(dy+off)*730,self.damage,False,.95))
        events.append('shoot')
        self.player_attack='shoot';self.player_pose=.19;self.effects.append(('muzzle',self.x+dx*32,self.y-48,.17))
    def step(self,dt,dx=0,jump=False,interact=False,shoot=False,melee=False,special=False,dodge=False,vision=False,aim=None):
        if self.done or self.failed:return []
        events=[];self.time+=dt
        for n in ('invuln','shield','shoot_cd','melee_cd','skill_cd','dodge_cd','dash','skill_flash','player_pose'):setattr(self,n,max(0.,getattr(self,n)-dt))
        self.effects=[(k,x,y,t-dt) for k,x,y,t in self.effects if t>dt]
        self.energy=max(0.,self.energy-dt*16) if vision else min(100.,self.energy+dt*24)
        self.recharge+=dt
        if self.recharge>=mode(self.diff).recharge and self.ammo<self.max_ammo:self.ammo+=1;self.recharge=0.
        if self.escape is not None:
            self.escape=max(0.,self.escape-dt)
            if self.escape<=0:self.msg='The escape route collapsed!';self.hurt(self.hp*10,events,True);return events
        if dx:self.face='right' if dx>0 else 'left';self.walk+=dt*10
        if dodge and self.dodge_cd<=0:self.dodge_cd=2.1;self.invuln=.45;self.dash=.16;events.append('dodge');self.effects.append(('dash',self.x,self.y-45,.24))
        if special and self.skill_cd<=0:
            if self.agent==0 and self.ammo>=3:self.fire(aim or (self.x+300,self.y-48),events,3);self.skill_cd=4.5
            elif self.agent==1:self.dash=.24;self.invuln=.65;self.skill_cd=5.;events.append('dodge')
            elif self.agent==2:self.shield=2.5;self.skill_cd=7.;events.append('ward')
            self.skill_flash=.35
        velocity=(255,292,240)[self.agent]*(1.65 if self.dash>0 else 1.)
        lo=BOSS_LEFT if self.boss_started and not self.restored else 20
        old_x=self.x
        self.x=max(lo,min(self.right_limit(),self.x+(dx*velocity+self.player_recoil)*dt))
        self.player_recoil*=max(0.,1.-8*dt)
        if self.boss_alive and self.platform==9 and self.y>355:
            side=-1 if old_x<self.boss.x else 1
            if (self.x-self.boss.x)*side<BOSS_GAP:self.x=max(lo,min(self.right_limit(),self.boss.x+side*BOSS_GAP))
        if self.grounded:
            a,b,h=bounds(self.platform,self.time);self.y=h
            if jump and not self.jump_latch:self.vy=-620.;self.grounded=False;events.append('jump')
            elif not a+8<=self.x<=b-8:self.grounded=False;self.vy=0.
        self.jump_latch=jump
        if not self.grounded:
            old=self.y;self.vy+=1250*dt;self.y+=self.vy*dt
            if self.vy>=0:
                for i in range(len(PLATFORMS)):
                    a,b,h=bounds(i,self.time)
                    if old<=h+1<=self.y+1 and a+8<=self.x<=b-8:
                        self.y=h;self.vy=0.;self.grounded=True;self.platform=i;self.checkpoint=max(i,self.checkpoint);events.append('land');break
        if self.y>628:self.hurt(25,events);self.reset();events.append('fall');return events
        for x,i,off in LASERS:
            _,_,h=bounds(i,self.time)
            if laser_active(self.time,off) and abs(self.x-x)<18 and h-115<self.y<h+12:self.hurt(16,events)
        if interact and self.grounded:
            for j,(x,i) in enumerate(KEYS):
                if i==self.platform and abs(self.x-x)<42 and not self.mask&(1<<j):self.mask|=1<<j;self.points+=100;events.append('relic')
            if self.seals<3:
                x,i=SEALS[self.seals]
                if self.platform==i and abs(self.x-x)<58:
                    if not any(f.hp>0 and f.platform==i for f in self.foes) and vision and self.energy>0 and self.mask==7:
                        self.seals+=1;self.points+=180;events.append('seal');self.msg='The seal is broken. Proceed to the next exhibition.'
                    else:self.msg='Defeat the guardians and hold V while pressing E.'
            if self.seals==3 and not self.artifact and self.platform==8 and abs(self.x-3090)<48:
                self.artifact=True;self.hp=min(self.max_hp,self.hp+45);self.ammo=self.max_ammo;self.points+=500;events.append('artifact')
            if self.boss_started and not self.boss_alive and self.platform==9 and abs(self.x-4030)<65 and not self.restored:
                self.restored=True;self.escape=self.escape_seconds();self.points+=400;events.append('restore');self.msg='The Heart is restored. RUN to the exit!'
            if self.restored and self.platform==len(PLATFORMS)-1 and self.x>=END-40:self.done=True;events.append('complete');return events
        if not self.boss_started and self.artifact and self.platform==9 and self.x>=3440:
            n=round(850*mode(self.diff).hp);self.boss=Foe(3820,9,n,n,'keeper',cd=.85);self.foes.append(self.boss);self.boss_started=True;events.append('boss');self.msg='The Keeper awakens!'
        if aim is None:aim=(self.x+(1 if self.face=='right' else -1)*300,self.y-48)
        if shoot and self.shoot_cd<=0:self.fire(aim,events)
        if melee and self.melee_cd<=0:
            if self.boss_alive and abs(aim[0]-self.x)>1:self.face='right' if aim[0]>self.x else 'left'
            self.melee_cd=.48;events.append('melee');self.skill_flash=.25;self.player_attack='melee';self.player_pose=.26
            self.effects.append(('slash',self.x,self.y-50,.26))
            for f in self.foes:
                if f.hp>0 and abs(f.x-self.x)<(BOSS_MELEE if f is self.boss else 88) and abs(bounds(f.platform,self.time)[2]-self.y)<72 and (f is not self.boss or (f.x-self.x)*(1 if self.face=='right' else -1)>=0):self.hit(f,self.damage+9,events)
            if self.ward:
                for i,x in enumerate(CRYSTALS):
                    if abs(x-self.x)<88 and abs(self.y-490)<80:self.crystals[i]=max(0,self.crystals[i]-self.damage-9)
        for shot in self.shots[:]:
            shot.life-=dt;shot.x+=shot.vx*dt;shot.y+=shot.vy*dt
            if shot.life<=0 or not 0<shot.x<WIDTH or not 80<shot.y<630:self.shots.remove(shot);continue
            if shot.hostile:
                if abs(shot.x-self.x)<23 and self.y-78<shot.y<self.y+5:self.hurt(shot.damage,events);self.shots.remove(shot)
                continue
            if self.ward:
                hit=next((i for i,x in enumerate(CRYSTALS) if self.crystals[i]>0 and abs(shot.x-x)<32 and 370<shot.y<495),None)
                if hit is not None:self.crystals[hit]=max(0,self.crystals[hit]-shot.damage);self.shots.remove(shot);events.append('hit');continue
            for f in self.foes:
                h=bounds(f.platform,self.time)[2];radius=36 if f.kind=='keeper' else 22
                if f.hp>0 and abs(shot.x-f.x)<radius and h-(125 if f.kind=='keeper' else 78)<shot.y<h+6:self.hit(f,shot.damage,events);self.shots.remove(shot);break
        for f in self.foes:
            if f.hp<=0:continue
            a,b,h=bounds(f.platform,self.time);f.flash=max(0,f.flash-dt)
            if (f.kind!='keeper' and abs(self.x-f.x)>520) or (self.platform!=f.platform and abs(self.y-h)>90):continue
            delta=self.x-f.x;f.face=1 if delta>0 else -1;f.cd-=dt;f.pose=max(0.,f.pose-dt);f.move=0.
            if f.charge>0:
                old=f.x;remaining=f.target-f.x;step=min(abs(remaining),670*mode(self.diff).speed*dt)
                f.x+=math.copysign(step,remaining);f.move=(f.x-old)/dt;f.charge=max(0,f.charge-dt)
                if f.kind=='keeper':
                    side=-1 if old<self.x else 1
                    if (f.x-self.x)*side<BOSS_GAP and self.y>355:f.x=max(BOSS_MIN,min(BOSS_MAX,self.x+side*BOSS_GAP));f.charge=0.
                    if int(self.time*60)%3==0:self.effects.append(('trail',old,h-75,.22))
                if not f.charge_hit and min(old,f.x)-128<self.x<max(old,f.x)+128 and self.y>h-65:self.hurt(32,events);f.charge_hit=True
                if abs(f.target-f.x)<2:f.charge=0.
                continue
            if f.wind>0:
                f.wind-=dt
                if f.wind<=0:
                    f.pose=.38
                    if f.kind=='keeper':self.effects.append(('burst',f.x,h-85,.36))
                    if f.attack=='melee' and abs(delta)<105 and abs(self.y-h)<60:self.hurt(25,events)
                    elif f.attack=='charge':
                        f.target=max(a+35,min(b-35,f.target));f.charge=min(.95,abs(f.target-f.x)/(670*mode(self.diff).speed)+dt);f.charge_hit=False;events.append('dodge')
                    elif f.attack=='wave':
                        for sign in (-1,1):self.shots.append(Shot(f.x,h-20,sign*310,0,24,True,2.5))
                    elif f.attack=='teleport':
                        old=f.x;options=[max(BOSS_MIN,min(BOSS_MAX,self.x+sign*275)) for sign in (-1,1)];f.x=max(options,key=lambda x:(abs(x-self.x)>=190,abs(x-old)));self.effects.append(('burst',old,h-85,.42));self.effects.append(('burst',f.x,h-85,.42));self.waves.append([self.x,.70,90]);events.append('teleport')
                    elif f.attack=='bolt':
                        ux=self.x-f.x;uy=self.y-42-(h-62);r=max(1,math.hypot(ux,uy))
                        for off in (-.19,0,.19):self.shots.append(Shot(f.x,h-62,ux/r*340,(uy/r+off)*340,19,True,2.2))
                        events.append('enemy_shot')
                    f.attack='';f.cd=(.86 if f.kind=='keeper' and self.phase==3 else 1.20 if f.kind=='keeper' else 1.45)*mode(self.diff).cooldown
                continue
            if f.kind=='keeper':
                gap=abs(delta);direction=f.face
                target_gap=(230 if self.ward else 175 if self.phase==3 else 215)
                if gap<target_gap-25:direction=-f.face
                elif gap>target_gap+25:direction=f.face
                else:direction=0
                if direction and (f.x<=BOSS_MIN+8 and direction<0 or f.x>=BOSS_MAX-8 and direction>0):direction=0
                speed=(205 if self.phase==3 else 165)*mode(self.diff).speed
                if self.ward:speed*=.8
                old=f.x;f.x=max(BOSS_MIN,min(BOSS_MAX,f.x+(direction*speed+f.recoil)*dt));f.recoil*=max(0.,1.-9*dt);f.move=(f.x-old)/dt
                if f.cd<=0:
                    patterns=('bolt','wave','teleport') if self.ward else ('charge','bolt','wave','teleport','bolt') if self.phase==3 else ('charge','bolt','wave','bolt','teleport')
                    f.attack=patterns[f.attack_index%len(patterns)];f.attack_index+=1
                    f.wind=.52 if self.phase==3 else .70;f.target=max(BOSS_MIN,min(BOSS_MAX,self.x-f.face*BOSS_GAP));events.append('warning')
            else:
                if abs(delta)>65:f.x=max(a+30,min(b-30,f.x+f.face*95*mode(self.diff).speed*dt))
                elif f.cd<=0:f.attack='melee';f.wind=.55;events.append('warning')
        if self.boss_alive and self.platform==9 and self.y>355:
            f=self.boss;side=-1 if self.x<f.x else 1
            if abs(self.x-f.x)<BOSS_GAP:
                self.x=max(BOSS_LEFT,min(BOSS_RIGHT,f.x+side*BOSS_GAP))
                if abs(self.x-f.x)<BOSS_GAP:f.x=self.x-side*BOSS_GAP
        if self.boss_started and not self.boss_alive:self.shots=[b for b in self.shots if not b.hostile];self.waves.clear()
        for wave in self.waves[:]:
            wave[1]-=dt
            if wave[1]<=0:
                if abs(self.x-wave[0])<wave[2] and self.y>420:self.hurt(32,events)
                self.waves.remove(wave)
        return events

def draw(g,pg,win,res,gold,white,teal):
    s=g.trial;w,h=win.get_size();cam=int(max(0,min(WIDTH-w,(BOSS_LEFT+BOSS_RIGHT)/2-w/2 if s.boss_alive else s.x-w*.45)));g.side_cam=cam
    win.blit(res.art('side_gallery.jpg'),(0,0),(cam,0,w,h))
    for i in range(len(PLATFORMS)):
        a,b,y=bounds(i,s.time);y=int(y);xx=int(a-cam);ww=b-a
        if xx+ww<0 or xx>w:continue
        if i==2:
            for x in (xx+20,xx+ww-20):
                for yy in range(100,y,14):pg.draw.ellipse(win,(159,117,76),(x-4,yy,8,15),2)
        tile=res.art('side_ledge.png')
        for x in range(0,ww,256):win.blit(tile,(xx+x,y),(0,0,min(256,ww-x),50))
    for (a,b,y),(na,_,_) in zip(PLATFORMS,PLATFORMS[1:]):
        for x in range(b+5,na-5,15):pg.draw.polygon(win,(152,139,154),[(x-cam,614),(x+7-cam,590),(x+14-cam,614)])
    def icon(name,x,y,size):
        art=res.art(name,size);win.blit(art,art.get_rect(midbottom=(int(x-cam),int(y))))
    for j,(x,i) in enumerate(KEYS):
        if not s.mask&(1<<j):
            y=bounds(i,s.time)[2];icon('fragment_2.png',x,y-5,(38,54));res.text(win,'[E] RELIC KEY',(x-cam,y-78),14,gold,bold=True,anchor='center',shadow=True)
    for j,(x,i) in enumerate(SEALS):
        y=bounds(i,s.time)[2];color=teal if j<s.seals else (185,113,235);pg.draw.circle(win,color,(int(x-cam),int(y-51)),38,3);icon('fragment_2.png',x,y-12,(34,52));res.text(win,'SEAL '+str(j+1)+(' • OPEN' if j<s.seals else ' [V+E]'),(x-cam,y-105),14,color,bold=True,anchor='center',shadow=True)
    if not s.artifact:icon('fragment_2.png',3090,475,(60,92));res.text(win,'FINAL FRAGMENT [E]',(3090-cam,365),15,gold,bold=True,anchor='center',shadow=True)
    icon('heart.png',4030,490,(105,155))
    if s.restored:res.text(win,'HEART RESTORED',(4030-cam,310),17,gold,bold=True,anchor='center',shadow=True)
    if not s.restored and s.boss_started and not s.boss_alive:res.text(win,'RESTORE [E]',(4030-cam,310),17,gold,bold=True,anchor='center',shadow=True)
    icon('exit.png',END,515,(105,145));res.text(win,'EXIT [E]',(END-cam,345),17,gold,bold=True,anchor='center',shadow=True)
    limits=[s.right_limit()] + ([BOSS_LEFT] if s.boss_started and not s.restored else [])
    for x in limits:
        if x>=WIDTH-24:continue
        sx=int(x-cam)
        if -15<=sx<=w+15:
            pg.draw.rect(win,(72,44,100),(sx-8,125,16,435));pg.draw.line(win,(221,166,253),(sx,125),(sx,560),3)
            for yy in range(145,550,27):pg.draw.line(win,(165,108,201),(sx-8,yy),(sx+8,yy+12),2)
    for x,i,off in LASERS:
        y=int(bounds(i,s.time)[2]);xx=int(x-cam);active=laser_active(s.time,off)
        pg.draw.rect(win,(143,109,81),(xx-12,y-123,24,10),border_radius=3)
        if active:pg.draw.line(win,(173,67,211),(xx,y-113),(xx,y),10);pg.draw.line(win,(251,206,255),(xx,y-113),(xx,y),3)
        else:pg.draw.line(win,(83,175,181),(xx,y-113),(xx,y),1)
    if s.ward:
        for i,x in enumerate(CRYSTALS):
            if s.crystals[i]>0:
                icon('crystal.png',x,490,(90,125));pg.draw.rect(win,(55,28,66),(x-cam-38,350,76,7));pg.draw.rect(win,(200,120,246),(x-cam-38,350,int(76*s.crystals[i]/round(95*mode(s.diff).hp)),7));res.text(win,'WARD CRYSTAL',(x-cam,330),14,gold,bold=True,anchor='center',shadow=True)
    for f in s.foes:
        if f.hp<=0 or not -100<f.x-cam<w+100:continue
        fy=int(bounds(f.platform,s.time)[2]);fx=int(f.x-cam);boss=f.kind=='keeper';size=(150,174) if boss else (93,108)
        img=pg.transform.smoothscale(res.dirs[f.kind]['right' if f.face>0 else 'left'][int(s.time*(10 if f.charge else 7))%4 if (abs(f.move)>5 or not boss) and not f.wind else 0],size)
        if boss and (f.wind or f.pose or f.charge):img=pg.transform.rotate(img,(-f.face)*(7 if f.wind else -12 if f.charge else 5))
        if f.flash>0:img=img.copy();img.fill((65,25,45,0),special_flags=pg.BLEND_RGBA_ADD)
        if f.charge:pg.draw.line(win,(232,143,99),(fx-int(f.face*64),fy-62),(fx,fy-62),4)
        if f.wind:
            pg.draw.ellipse(win,(245,124,94),(fx-58,fy-15,116,20),2);res.text(win,f.attack.upper()+'!',(fx,fy-size[1]-24),16,(255,153,105),bold=True,anchor='center',shadow=True)
            if f.attack=='charge':
                pg.draw.line(win,(243,124,86),(fx,fy-13),(int(f.target-cam),fy-13),3)
                end=int(f.target-cam);sgn=1 if end>fx else -1
                pg.draw.polygon(win,(255,188,105),[(end,fy-13),(end-sgn*16,fy-22),(end-sgn*16,fy-4)])
            if boss:
                rr=int(25+12*math.sin(s.time*18));cx=fx+f.face*45;cy=fy-95
                pg.draw.circle(win,(147,62,206),(cx,cy),rr,4);pg.draw.circle(win,(248,198,255),(cx,cy),rr//2,2)
        win.blit(img,img.get_rect(midbottom=(fx,fy+3)))
        if boss and s.ward:pg.draw.ellipse(win,(180,104,234),(fx-78,fy-168,156,174),3)
        if not boss:pg.draw.rect(win,(40,25,47),(fx-29,fy-115,58,6));pg.draw.rect(win,(192,123,229),(fx-29,fy-115,int(58*f.hp/f.max_hp),6))
    for x,t,r in s.waves:pg.draw.ellipse(win,(255,135,155),(int(x-cam-r),475,int(2*r),20),3)
    fxlayer=pg.Surface((w,h),pg.SRCALPHA)
    for kind,x,y,t in s.effects:
        xx=int(x-cam);yy=int(y);alpha=min(220,int(t*650));r=int(12+(1-min(1,t/.42))*48)
        color=(218,128,255,alpha) if kind in ('burst','trail') else (255,209,111,alpha)
        if kind=='slash':
            sign=1 if s.face=='right' else -1
            pg.draw.arc(fxlayer,color,(xx-12 if sign>0 else xx-145,yy-66,158,132),-1.25 if sign>0 else 1.9,1.25 if sign>0 else 4.4,7)
        elif kind in ('burst','trail','dash'):pg.draw.circle(fxlayer,color,(xx,yy),r,3)
        else:
            for j in range(8):
                angle=j*math.pi/4;pg.draw.line(fxlayer,color,(xx+int(r*.35*math.cos(angle)),yy+int(r*.35*math.sin(angle))),(xx+int(r*math.cos(angle)),yy+int(r*math.sin(angle))),2)
    win.blit(fxlayer,(0,0))
    for b in s.shots:
        c=(224,106,248) if b.hostile else teal;xx=int(b.x-cam);yy=int(b.y);norm=max(1,math.hypot(b.vx,b.vy));tail=35 if b.hostile else 22
        end=(int(xx-b.vx/norm*tail),int(yy-b.vy/norm*tail));pg.draw.line(win,c,end,(xx,yy),8 if b.hostile else 5);pg.draw.line(win,white,end,(xx,yy),2);pg.draw.circle(win,c,(xx,yy),9 if b.hostile else 6);pg.draw.circle(win,white,(xx,yy),3)
    px,py=int(s.x-cam),int(s.y);img=pg.transform.smoothscale(res.dirs[g.agent_id()][s.face][int(s.walk)%4],(96,108))
    if s.player_pose>0 or s.dash>0 or not s.grounded:img=pg.transform.rotate(img,(1 if s.face=='left' else -1)*(13 if s.player_attack=='melee' and s.player_pose else 7))
    if s.invuln>0 and int(s.time*12)%2:img=img.copy();img.set_alpha(150)
    win.blit(img,img.get_rect(midbottom=(px,py+3)))
    if s.shield>0:pg.draw.ellipse(win,(164,133,244),(px-47,py-104,94,110),3)
    if s.skill_flash>0:pg.draw.arc(win,gold,(px-78,py-113,156,135),-1.1 if s.face=='right' else 1.8,1.4 if s.face=='right' else 4.3,5)
    pg.draw.rect(win,(12,17,29),(0,0,w,77));pg.draw.line(win,gold,(0,76),(w,76),2)
    title='THE KEEPER’S ARENA' if s.boss_started else 'THE RITUAL CHAMBER' if s.mask==7 else 'THE SEALED RELIQUARY'
    res.text(win,'III  /  '+title,(25,10),26,gold,True,True)
    res.text(win,f'{g.agent_id().upper()}   HP {s.hp}/{s.max_hp}   •   PULSE {s.ammo}/{s.max_ammo}   •   FRAGMENTS {g.artifacts}/3   •   SEALS {s.seals}/3',(25,45),17,white,bold=True)
    g.ui((w-135,16,112,42),'PAUSE','pause',True)
    if s.boss_alive:
        bx=w//2-250;pg.draw.rect(win,(26,21,43),(bx,84,500,25),border_radius=5)
        pg.draw.rect(win,(168,80,211) if s.ward else (199,66,105),(bx+3,87,int(494*s.boss.hp/s.boss.max_hp),19),border_radius=4)
        pg.draw.rect(win,gold,(bx,84,500,25),2,border_radius=5)
        for frac in (.30,.65):pg.draw.line(win,gold,(bx+3+int(494*frac),87),(bx+3+int(494*frac),105),1)
        res.text(win,'THE KEEPER — '+('WARD ACTIVE' if s.ward else 'PHASE '+str(s.phase)) + f'  •  {s.boss.hp}/{s.boss.max_hp}',(w//2,96),15,white,bold=True,anchor='center',shadow=True)
        if s.boss.wind>0:
            cue={'charge':'CHARGE — JUMP OR DODGE','wave':'GROUND WAVE — JUMP','bolt':'ARCANE VOLLEY — MOVE','teleport':'CURSE MARK — KEEP MOVING'}.get(s.boss.attack,'')
            res.text(win,cue,(w//2,123),15,(255,190,123),bold=True,anchor='center',shadow=True)
    if s.escape is not None:res.text(win,f'ESCAPE  {math.ceil(s.escape):02d}s',(w//2,105),29,(255,145,100),bold=True,anchor='center',shadow=True)
    pg.draw.rect(win,(12,17,29),(0,625,w,95));pg.draw.line(win,gold,(0,625),(w,625),2)
    res.text(win,s.objective(),(24,638),19,gold,bold=True)
    res.text(win,'A/D move • SPACE jump • click shoot • X melee • Q skill • SHIFT dodge • V vision • E interact',(24,673),16,teal)
    pg.draw.line(win,(72,67,82),(895,650),(1090,650),3);pg.draw.circle(win,gold,(int(895+195*s.x/WIDTH),650),5)
