import math
from dataclasses import dataclass

@dataclass
class Whisper:
    energy:float=100.;active:bool=False;exhausted:bool=False
    def toggle(self):
        if self.active:self.active=False
        elif self.energy>=18 and not self.exhausted:self.active=True
        return self.active
    def step(self,dt,agent):
        if self.active:
            self.energy=max(0.,self.energy-dt*(9 if agent=='elara' else 13))
            if self.energy<=0:self.active=False;self.exhausted=True
        else:
            self.energy=min(100.,self.energy+dt*19)
            if self.energy>=35:self.exhausted=False

CAMERAS=((710,240,0.9),(1425,760,1.8),(2070,1420,3.2))
SECRET_GATE=(860,595,42,215)

def scan_angle(t,off):return off+math.sin(t*.75+off)*.95

def in_cone(origin,target,angle,radius=300,half=.36):
    dx,dy=target[0]-origin[0],target[1]-origin[1]
    if math.hypot(dx,dy)>radius:return False
    return abs((math.atan2(dy,dx)-angle+math.pi)%math.tau-math.pi)<=half

def can_move(old,new,enemies,radius=17):
    for x,y,r in enemies:
        after=math.hypot(new[0]-x,new[1]-y)
        if after<radius+r and after<math.hypot(old[0]-x,old[1]-y)-1e-6:return False
    return True

@dataclass(frozen=True)
class Difficulty:
    name:str;hp:float;damage:float;speed:float;cooldown:float;detection:float;alert_radius:int
    memory:float;revives:int;ammo:float;recharge:float;fire_delay:float;description:str

MODES={
 'explorer':Difficulty('Explorer',.80,.65,.80,1.35,.85,0,3.,3,1.25,2.3,.22,'Forgiving combat and extra supplies'),
 'adventurer':Difficulty('Adventurer',1.,1.,1.,1.,1.,330,6.,2,1.,3.2,.25,'Tactical enemies and balanced supplies'),
 'nightmare':Difficulty('Nightmare',1.30,1.35,1.16,.78,1.2,520,9.,1,.80,4.,.29,'Relentless pursuit and scarce supplies')}
DEFAULT='adventurer'

def mode(key):return MODES[key]

def enemy_stats(kind,level,key):
    hp,speed,damage=(104,150,19) if kind=='guard' else (185,145,26);d=mode(key);k=1+level*.10
    return round(hp*d.hp*k),speed*d.speed,max(1,round(damage*d.damage*k)),1.05*d.cooldown

def armor_damage(amount,kind,attack,windup,ranged):
    return max(1,round(amount*(.65 if kind=='statue' and ranged and not windup and attack=='idle' else 1.)))

def soundtrack(state,boss=False):
    if state in ('intro','brief','level_done'):return 'transition'
    if state=='play' and boss:return 'boss'
    if state in ('restoration','victory'):return 'triumph'
    return 'silence'

def soundscape(state,level=0,boss=False,restored=False,help_back='menu'):
    if state=='platform':return 'sanctum'
    if state=='help':state=help_back
    if state in ('menu','select','settings'):return 'menu'
    if state in ('play','puzzle','journal','pause','confirm_restart') and not boss and not restored:return ('gallery','clockwork','sanctum')[level]
    return 'silence'

DIRECTIONS=('down','left','right','up')

def face_to(x,y,prev='down'):
    if abs(x)<1e-6 and abs(y)<1e-6:return prev
    if abs(x)>abs(y)+1e-6:return 'left' if x<0 else 'right'
    return 'up' if y<0 else 'down'

def frame_of(walking,clock):return int(clock)%4 if walking else 0
