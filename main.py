import json,math,random,heapq
from pathlib import Path
import pygame

from levels import LEVELS,AGENTS,WORLD_W,WORLD_H,build
from rules import Whisper,CAMERAS,SECRET_GATE,scan_angle,in_cone,can_move,MODES,DEFAULT,mode,enemy_stats,armor_damage,soundtrack,soundscape,DIRECTIONS,face_to,frame_of
import scenes,immersion,chapter2,chapter3,puzzles

BASE=Path(__file__).resolve().parent
ASSET=BASE/'assets'
SAVE=BASE/'museum_final_checkpoint.json'
W,H,HUD=1120,720,76
VIEW_H=H-HUD
V=pygame.Vector2
GOLD,WHITE,MUTED,NIGHT,TEAL,PINK=(217,176,100),(246,238,222),(174,181,195),(12,17,31),(99,216,224),(242,118,151)

pygame.mixer.pre_init(22050,-16,2,512)
pygame.init()
window=pygame.display.set_mode((W,H))
pygame.display.set_caption('The Whispering Museum — Museum Edition')
clock=pygame.time.Clock()
VIGNETTE=pygame.Surface((W,VIEW_H),pygame.SRCALPHA)
for n in range(0,75,10):pygame.draw.rect(VIGNETTE,(0,0,0,int(14*(1-n/75))),(n,n,W-n*2,VIEW_H-n*2),8)

def clamp(v,lo,hi):return max(lo,min(hi,v))

def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])

def axis(k):return V(int(k[pygame.K_d] or k[pygame.K_RIGHT])-int(k[pygame.K_a] or k[pygame.K_LEFT]),int(k[pygame.K_s] or k[pygame.K_DOWN])-int(k[pygame.K_w] or k[pygame.K_UP]))

def shade(c,k):return tuple(int(clamp(v*k,0,255)) for v in c[:3])

class Resources:
    def __init__(self):
        S=ASSET/'sprites';img=lambda p:pygame.image.load(str(p)).convert_alpha()
        self.dirs={n:{d:[img(S/f'{n}_{i}.png' if d=='down' else S/'directional'/f'{n}_{d}_{i}.png') for i in range(4)] for d in DIRECTIONS} for n in ('elara','vera','raven','guard','statue','keeper')}
        self.sprites={n:v['down'] for n,v in self.dirs.items()}
        self.fonts={};self.cache={};self.scaled={}
    def art(self,name,size=None):
        if name not in self.cache:img=pygame.image.load(str(ASSET/'museum'/name));self.cache[name]=img.convert_alpha() if name.endswith('.png') else img.convert()
        img=self.cache[name]
        if size is None:return img
        key=(name,tuple(size))
        if key not in self.scaled:
            k=min(size[0]/img.get_width(),size[1]/img.get_height())
            self.scaled[key]=pygame.transform.smoothscale(img,(max(1,round(img.get_width()*k)),max(1,round(img.get_height()*k))))
        return self.scaled[key]
    def font(self,size,fancy=False,bold=False):
        key=(size,fancy,bold)
        if key not in self.fonts:self.fonts[key]=pygame.font.SysFont('georgia' if fancy else 'arial',size,bold=bold)
        return self.fonts[key]
    def text(self,target,value,pos,size=22,color=WHITE,fancy=False,bold=False,anchor='topleft',shadow=False):
        f=self.font(size,fancy,bold);surf=f.render(str(value),True,color);r=surf.get_rect()
        setattr(r,anchor,(int(pos[0]),int(pos[1])))
        if shadow:target.blit(f.render(str(value),True,(3,5,14)),r.move(2,2))
        target.blit(surf,r)
        return r

res = Resources()

class Audio:
    def __init__(self):
        self.available=bool(pygame.mixer.get_init());self.enabled=True
        self.effects={};self.current=None;self.playing=None;self.pending=None
        self.ambient=None;self.amb_ch=None;self.fade=0.
        self.music_volume=.48;self.ambience_volume=.60;self.effects_volume=.68
        self.last_fx={};self.gains={}
        if self.available:
            pygame.mixer.set_num_channels(12);pygame.mixer.set_reserved(1)
            self.amb_ch=pygame.mixer.Channel(0)
            for p in (ASSET/'sfx').glob('*.wav'):
                try:
                    sound=pygame.mixer.Sound(str(p))
                    gain={'footstep':.26,'hover':.10,'shoot':.43,'hit':.50,'hurt':.48,'ambient_gallery':.62,'ambient_clockwork':.60,'ambient_sanctum':.64}.get(p.stem,.54)
                    self.gains[p.stem]=gain
                    sound.set_volume(gain if p.stem.startswith('ambient_') else gain*self.effects_volume)
                    self.effects[p.stem]=sound
                except pygame.error:pass
    def play(self,name):
        if self.enabled and self.available and name in self.effects:
            now=pygame.time.get_ticks()
            limit={'footstep':140,'hover':150,'shoot':75,'hit':95,'hurt':180,'enemy_shot':120}.get(name,45)
            if now-self.last_fx.get(name,-10000)<limit:return
            self.last_fx[name]=now;self.effects[name].play()
    def set_mix(self,kind):
        key=kind+'_volume';value=getattr(self,key);levels=(0.,.25,.50,.75,1.)
        setattr(self,key,next((v for v in levels if v>value+.01),0.));self.apply_mix()
    def apply_mix(self):
        if not self.available:return
        pygame.mixer.music.set_volume(self.music_volume if self.enabled else 0.)
        self.amb_ch.set_volume(self.ambience_volume*(.68 if self.ambient=='menu' else 1.) if self.enabled else 0.)
        for name,sound in self.effects.items():
            if not name.startswith('ambient_'):sound.set_volume(self.gains[name]*self.effects_volume)
    def ambience(self,name):
        if self.ambient==name:return
        self.ambient=name
        if not self.available:return
        self.amb_ch.stop()
        snd=self.effects.get('ambient_gallery' if name=='menu' else 'ambient_'+name)
        if snd is not None:self.amb_ch.play(snd,loops=-1,fade_ms=650)
        self.amb_ch.set_volume(self.ambience_volume*(.68 if self.ambient=='menu' else 1.) if self.enabled else 0.)
    def music(self,name):
        if self.current==name:return
        self.current=name
        if not self.available:return
        if name=='silence':
            self.pending=None;self.playing=None;self.fade=0.
            pygame.mixer.music.fadeout(140)
        elif self.playing is None:self.start_track(name)
        else:self.pending=name;self.fade=.55
    def hush(self):
        self.ambience('silence');self.music('silence')
        if self.available:
            for i in range(1,pygame.mixer.get_num_channels()):pygame.mixer.Channel(i).stop()
    def start_track(self,name):
        self.pending=None
        p=immersion.music_candidate(ASSET/'approved_music',name)
        pygame.mixer.music.stop();self.playing=None
        if p is None:return
        try:
            pygame.mixer.music.load(str(p));pygame.mixer.music.set_volume(self.music_volume if self.enabled else 0.)
            pygame.mixer.music.play(-1,fade_ms=750);self.playing=name
        except pygame.error:pass
    def step(self,dt):
        if not self.available or self.pending is None:return
        self.fade=max(0,self.fade-dt)
        pygame.mixer.music.set_volume(self.music_volume*self.fade/.55 if self.enabled else 0.)
        if self.fade<=0:self.start_track(self.pending)
    def toggle(self):
        self.enabled=not self.enabled
        if self.available:
            pygame.mixer.music.set_volume(self.music_volume if self.enabled else 0.)
            self.amb_ch.set_volume(self.ambience_volume*(.68 if self.ambient=='menu' else 1.) if self.enabled else 0.)
            if not self.enabled:
                for i in range(1,pygame.mixer.get_num_channels()):pygame.mixer.Channel(i).stop()
        return self.enabled

audio = Audio()

def panel(surface, rect, fill=(16, 25, 43), border=GOLD, radius=14, alpha=240):
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(layer, (*fill, alpha), layer.get_rect(), border_radius=radius)
    pygame.draw.rect(layer, (*border, 225), layer.get_rect().inflate(-5, -5), 2,border_radius=radius)
    surface.blit(layer, rect.topleft)

def fancy_panel(surface,rect,fill=(13,20,30),border=GOLD,alpha=237):
    panel(surface,rect,fill,border,radius=10,alpha=alpha)
    inner=rect.inflate(-17,-17);pygame.draw.rect(surface,(126,91,52),inner,1,border_radius=7)
    for x,y,sx,sy in ((rect.left+9,rect.top+9,1,1),(rect.right-9,rect.top+9,-1,1),(rect.left+9,rect.bottom-9,1,-1),(rect.right-9,rect.bottom-9,-1,-1)):
        pygame.draw.lines(surface,border,False,[(x+sx*25,y),(x,y),(x,y+sy*25)],3)
        pygame.draw.polygon(surface,border,[(x,y-4),(x+4,y),(x,y+4),(x-4,y)])

def button(surface, r, title, primary=False, active=True):
    mouse = pygame.mouse.get_pos()
    hovering = r.collidepoint(mouse) and active
    base = (73, 45, 64) if primary else (25, 39, 60)
    edge = (254, 216, 126) if hovering else (196, 154, 90)
    if not active: edge, base = (85, 85, 91), (38, 41, 51)
    pygame.draw.rect(surface, (4, 8, 17), r.move(0, 5), border_radius=9)
    pygame.draw.rect(surface, shade(base, 1.4 if hovering else 1), r,border_radius=9)
    pygame.draw.rect(surface, edge, r, 2, border_radius=9)
    size=20 if r.w<160 else 23
    while size>12 and res.font(size,False,True).size(title)[0]>r.w-16:size-=1
    res.text(surface, title, r.center, size,WHITE if active else (120, 124, 139), bold=True, anchor='center')
    return hovering

def bar(surface, x, y, width, height, fraction, color, label=None):
    pygame.draw.rect(surface, (8, 13, 25), (x, y, width, height), border_radius=6)
    inner = max(0, int((width - 4) * clamp(fraction, 0, 1)))
    if inner:
        pygame.draw.rect(surface, color, (x + 2, y + 2, inner, height - 4), border_radius=5)
        pygame.draw.line(surface, shade(color, 1.35), (x + 5, y + 4),(x + inner - 2, y + 4), 2) if inner > 8 else None
    pygame.draw.rect(surface, GOLD, (x, y, width, height), 1, border_radius=6)
    if label:res.text(surface, label, (x + width // 2, y + height // 2), 14, WHITE,bold=True, anchor='center')

class Museum:
    def __init__(self,idx,seed):
        self.data=build(idx,seed)
        self.objects=[(k,pygame.Rect(x,y,w,h)) for k,x,y,w,h in self.data['objects']]
        self.solids=[pygame.Rect(0,0,WORLD_W,65),pygame.Rect(0,WORLD_H-65,WORLD_W,65),pygame.Rect(0,0,65,WORLD_H),pygame.Rect(WORLD_W-65,0,65,WORLD_H)]+[r.inflate(-8,-6) for k,r in self.objects]
        self.gates=[];self.surface=res.art(f'world_{idx}.jpg')
    def blocked(self, x, y, radius=18):
        hit=pygame.Rect(round(x-radius),round(y-radius),radius*2,radius*2)
        return any(hit.colliderect(r) for r in self.solids+self.gates)
    def move(self, pos, velocity, dt, radius=19):
        x,y=pos;dx,dy=velocity
        nx=clamp(x+dx*dt,76,WORLD_W-76)
        if not self.blocked(nx,y,radius):x=nx
        ny=clamp(y+dy*dt,76,WORLD_H-76)
        if not self.blocked(x,ny,radius):y=ny
        return x,y
    def line_clear(self,a,b):
        d=dist(a,b);steps=max(1,int(d/25))
        for i in range(1,steps):
            t=i/steps;x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
            if self.blocked(x,y,8):return False
        return True
    def route(self,a,b):
        step=58
        maxx=(WORLD_W-1)//step;maxy=(WORLD_H-1)//step
        start=(int(a[0]/step),int(a[1]/step))
        goal=(int(b[0]/step),int(b[1]/step))
        if start==goal:return [b]
        def free(n):
            return 0<=n[0]<=maxx and 0<=n[1]<=maxy and not self.blocked(n[0]*step+step/2,n[1]*step+step/2,18)
        heap=[(0,start)];came={};cost={start:0}
        moves=[(1,0),(-1,0),(0,1),(0,-1)]
        explored=0
        while heap and explored<800:
            _,cur=heapq.heappop(heap);explored+=1
            if cur==goal:break
            for dx,dy in moves:
                nxt=(cur[0]+dx,cur[1]+dy)
                if not free(nxt):continue
                new=cost[cur]+1
                if nxt not in cost or new<cost[nxt]:
                    cost[nxt]=new;came[nxt]=cur
                    priority=new+abs(nxt[0]-goal[0])+abs(nxt[1]-goal[1])
                    heapq.heappush(heap,(priority,nxt))
        if goal not in came:return [b]
        nodes=[];cur=goal
        while cur!=start and cur in came:nodes.append((cur[0]*step+step/2,cur[1]*step+step/2));cur=came[cur]
        nodes.reverse()
        return nodes or [b]

class Enemy:
    def __init__(self,info,idx,level,diff):
        self.kind=info['kind'];self.pos=V(info['at']);self.way=[V(p) for p in info['way']];self.wi=0
        self.diff=mode(diff);self.hp,self.speed,self.power,self.recovery=enemy_stats(self.kind,level,diff);self.max_hp=self.hp
        self.memory=0.;self.seen=self.pos.copy();self.attack='';self.aim=self.pos.copy();self.lock=0.;self.stun=0.
        self.strafe=1 if idx%2 else -1;self.radius=26 if self.kind=='guard' else 32
        self.cool=1.0+idx*.19;self.repath=idx*.12;self.path=[];self.facing=V(0,1);self.sdir='down'
        self.walking=False;self.wclock=0.;self.state='PATROL'
        self.atime=0.;self.adur=.4;self.action='idle';self.htime=0.;self.dead_t=0.;self.windup=0.
    @property
    def alive(self):return self.hp>0
    def damage(self,amount,game,ranged=False):
        if not self.alive:return
        amount=armor_damage(amount,self.kind,self.action if self.atime>0 else 'idle',self.windup,ranged)
        self.state='CHASE';self.memory=self.diff.memory;self.seen=game.player.pos.copy()
        self.hp-=amount;self.htime=.22;game.dmg_txt.append([self.pos.x,self.pos.y-80,str(amount),.7])
        if self.lock<=0 and self.windup<=0:self.stun=.08 if self.kind=='guard' else .045;self.lock=.65
        delta=self.pos-game.player.pos
        if delta.length_squared()>0 and self.kind=='guard' and self.stun>0 and self.windup<=0:
            self.pos.update(game.museum.move(self.pos,delta.normalize()*160,.055,self.radius*.70))
        audio.play('hit');game.spark(self.pos,(240,182,92),10)
        if self.hp<=0:game.score+=150;game.kills+=1;game.notify('Guardian defeated! +150',2.3);audio.play('unlock')
    def alert(self,pos):
        self.state='CHASE';self.memory=self.diff.memory;self.seen=V(pos)
    def advance(self,target,dt,game,speed=None):
        delta=V(target)-self.pos
        if delta.length_squared()<1:return
        direction=delta.normalize();old=self.pos.copy()
        self.pos.update(game.museum.move(self.pos,direction*(speed or self.speed),dt,self.radius*.70))
        if self.pos.distance_to(old)>.2:self.facing=direction
    def strike(self,game):
        p=game.player
        if self.attack=='melee':
            if self.pos.distance_to(p.pos)<79 and game.museum.line_clear(self.pos,p.pos):game.hurt_hero(self.power)
            game.spark(self.pos,(231,210,175),12)
        else:
            ang=math.atan2(self.aim.y-self.pos.y,self.aim.x-self.pos.x)
            for off in (-.08,.08) if self.diff.name=='Nightmare' else (0,):game.fire(self.pos,self.pos+V(math.cos(ang+off),math.sin(ang+off))*200,self.power,410)
        self.cool=self.recovery
    def update(self,dt,game):
        if not self.alive:self.dead_t+=dt;return
        for nm in ('atime','htime','cool','stun','lock','memory'):setattr(self,nm,max(0,getattr(self,nm)-dt))
        p=game.player;distance=self.pos.distance_to(p.pos);clear=game.museum.line_clear(self.pos,p.pos)
        if self.windup>0:
            self.windup=max(0,self.windup-dt)
            if self.windup<=0:self.strike(game)
            return
        to_p=p.pos-self.pos
        dot=to_p.normalize().dot(self.facing) if to_p.length_squared()>0 else 1
        detected=(clear and (distance<95 or (distance<(390 if self.kind=='guard' else 310)*self.diff.detection and dot>(-.5 if self.state=='CHASE' else -.05))))
        heard=p.noise>.23 and distance<(180+p.noise*210)*self.diff.detection
        if detected or heard:
            fresh=self.state!='CHASE';self.alert(p.pos)
            if fresh:
                audio.play('alert')
                if self.diff.alert_radius:
                    for o in game.enemies:
                        if o is not self and o.alive and o.state=='PATROL' and o.pos.distance_to(self.pos)<self.diff.alert_radius:o.alert(p.pos)
        elif self.state=='CHASE' and self.memory<=0:self.state='SEARCH';self.memory=2.
        elif self.state=='SEARCH' and self.memory<=0:self.state='PATROL'
        if self.stun>0:return
        if self.state=='CHASE' and clear and self.cool<=0:
            if distance<(430 if self.kind=='guard' else 75):
                self.aim=p.pos.copy();statue=self.kind=='statue'
                self.attack='melee' if statue else 'shot';self.windup=(.42 if statue else .28)*(1.18 if self.diff.name=='Explorer' else 1.)
                self.action='melee' if statue else 'shoot';self.atime=self.adur=self.windup+.20
                self.sdir=face_to(to_p.x,to_p.y,self.sdir)
                return
        if self.state in ('CHASE','SEARCH'):
            target=p.pos if detected or heard else self.seen
            if not game.museum.line_clear(self.pos,target):
                self.repath-=dt
                if self.repath<=0:self.path=game.museum.route(self.pos,target);self.repath=.6+random.random()*.2
                if self.path:
                    if self.pos.distance_to(V(self.path[0]))<28:self.path.pop(0)
                    if self.path:target=V(self.path[0])
            else:self.path=[]
            if not clear or distance>(160 if self.kind=='guard' else 52) or self.state=='SEARCH':self.advance(target,dt,game)
            elif self.kind=='guard' and distance<115 and self.diff.name!='Explorer':self.advance(self.pos-to_p,dt,game,self.speed*.65)
            elif self.kind=='guard' and self.diff.name!='Explorer' and distance>115:self.advance(self.pos+V(-to_p.y,to_p.x)*self.strafe,dt,game,self.speed*.5)
        elif self.way:
            target=self.way[self.wi]
            if self.pos.distance_to(target)<22:self.wi=(self.wi+1)%len(self.way)
            else:self.advance(target,dt,game,self.speed*.62)

class Game:
    def __init__(self):
        self.state='menu';self.running=True;self.hero=0;self.level=0;self.diff=DEFAULT
        self.museum=None;self.player=None;self.trial=None;self.restored=False;self.escape_t=None
        self.help_back='menu';self.back='play';self.side_dead=False;self.side_cam=0;self.buttons=[];self.hover=None
        self.time=0.;self.ltime=0.;self.ttime=0.;self.seed=random.randrange(1,2**31);self.camera=V(0,0);self.show_map=True;self.msg='';self.msg_t=0
        self.score=0;self.kills=0;self.artifacts=0;self.lives=mode(self.diff).revives
        self.achv=set();self.echoes=0;self.alarms=0;self.stats0=None;self.saved=self.load()
        self.pvals=[0,0,0];self.slot=0;self.perr='';self.bits=[]
        audio.music('silence')
    def load(self):
        try:
            x=json.loads(SAVE.read_text(encoding='utf8'))
            if 0<=int(x.get('level',-1))<3 and 0<=int(x.get('selected',-1))<3:return x
        except (OSError,ValueError,TypeError):pass
        return None
    def save(self,next_level):
        if next_level>2:
            try:SAVE.unlink(missing_ok=True)
            except OSError:pass
            self.saved=None
        else:
            self.saved={'level':next_level,'selected':self.hero,'score':self.score,'artifacts':self.artifacts,'difficulty':self.diff,'continues':self.lives,'seed':self.seed,'kills':self.kills,'total_time':self.ttime,'achievements':sorted(self.achv),'echo_count':self.echoes,'alarms':self.alarms}
            try:SAVE.write_text(json.dumps(self.saved,indent=2),encoding='utf8')
            except OSError:pass
    def new_game(self):
        self.score=0;self.kills=0;self.artifacts=0;self.lives=mode(self.diff).revives;self.level=0;self.seed=random.randrange(1,2**31);self.ttime=0.
        self.achv=set();self.echoes=0;self.alarms=0;self.state='intro';self.scene_at=self.time;self.save(0)
    def load_game(self):
        if not self.saved:return
        self.level=int(self.saved['level'])
        self.hero=int(self.saved['selected'])
        self.score=int(self.saved.get('score',0))
        self.artifacts=int(self.saved.get('artifacts',0))
        self.diff=self.saved.get('difficulty',DEFAULT);self.diff=self.diff if self.diff in MODES else DEFAULT
        self.lives=int(self.saved.get('continues',mode(self.diff).revives));self.seed=int(self.saved.get('seed',17));self.kills=int(self.saved.get('kills',0));self.ttime=float(self.saved.get('total_time',0))
        self.achv=set(self.saved.get('achievements',[]));self.echoes=int(self.saved.get('echo_count',0));self.alarms=int(self.saved.get('alarms',0))
        self.state='brief';audio.play('click')
    def start(self):
        self.stats0=(self.score,self.kills,self.artifacts,self.ttime,set(self.achv),self.echoes,self.alarms)
        spec=AGENTS[self.hero]
        p=self.player=type('Player',(),{})()
        p.hp=p.max_hp=spec['health'];p.speed=spec['speed'];p.damage=spec['damage'];p.ammo=p.max_ammo=max(3,round(spec['ammo']*mode(self.diff).ammo))
        p.noise=0.;p.invuln=1.2;p.shield=0.;p.shoot_cd=0.;p.melee_cd=0.;p.skill_cd=0.;p.dodge_cd=0.;p.charge_cd=0.
        p.face=V(0,-1);p.walking=False;p.wclock=0.;p.step_t=0.;p.sdir='up';p.action='idle';p.atime=0.;p.adur=.3;p.htime=0.;p.dtime=0.;p.dash_vec=V(0,0);p.melee_aim=None;p.death_at=0.
        self.restored=False;self.escape_t=None;self.back='play';self.side_dead=False
        if self.level==2:
            p.pos=V(0,0);self.trial=chapter3.Chapter(self.diff,self.hero,p.max_hp,p.max_ammo,p.damage)
            self.side_cam=0;self.side_k=0;self.side_p=0;self.ltime=0;self.got_art=False;self.state='platform'
            self.sync_audio();audio.play('unlock');return
        self.trial=None
        self.museum=Museum(self.level,self.seed);data=self.museum.data;p.pos=V(data['start'])
        self.enemies=[Enemy(info,i,self.level,self.diff) for i,info in enumerate(data['enemies'])]
        self.bullets=[];self.bits=[];self.dmg_txt=[];self.hazard_t=0.;self.found=set();self.unlocked=False;self.got_art=False;self.stage=0;self.warned=False
        self.pvals=list(data['mechanism']['initial']) if self.level==0 else [];self.slot=0
        self.mood=immersion.Atmosphere();self.mood.say(spec['name'],immersion.HERO_LINES[self.hero][0],0,4.5)
        self.vision=Whisper();self.revealed=set();self.echo_got=False;self.alarm_t=0.;self.gate_open=False;self.ltime=0;self.camera=V(0,0)
        self.set_gates()
        self.state='play';self.notify('Find both clues. V reveals hidden memories; E interacts.' if self.level==0 else chapter2.objective(self),4)
        self.sync_audio();audio.play('unlock')
    def agent_id(self):return AGENTS[self.hero]['id']
    def update_side(self,dt,dx,jump,interact,shoot=False,melee=False,special=False,dodge=False,vision=False,aim=None):
        self.ltime+=dt;self.ttime+=dt
        s=self.trial;p=self.player
        events=s.step(dt,dx,jump,interact,shoot,melee,special,dodge,vision,aim)
        p.hp=s.hp;p.ammo=s.ammo;p.invuln=s.invuln;p.pos.update(s.x,s.y)
        self.kills+=s.kills-self.side_k;self.side_k=s.kills
        self.score+=s.points-self.side_p;self.side_p=s.points
        self.escape_t=s.escape;self.restored=s.restored
        if s.mask==7:self.award('Relic Passage')
        if s.seals==3:self.award('Ritual Complete')
        sounds={'jump':'dodge','land':'footstep','relic':'clue','seal':'unlock','artifact':'artifact','hurt':'hurt','shoot':'shoot','melee':'melee','hit':'hit','warning':'alert','teleport':'dash','enemy_shot':'enemy_shot','ward':'shield','boss_defeated':'death','restore':'artifact','fall':'hurt','dodge':'dash'}
        for event in events:
            if event in sounds:audio.play(sounds[event])
            if event=='artifact' and not self.got_art:self.got_art=True;self.artifacts+=1
            elif event=='boss':self.state='awakening';self.scene_at=self.time;audio.play('boss')
            elif event=='boss_defeated':self.award('Keeper Vanquished')
            elif event=='restore':self.award('Heart Restored');audio.play('alert')
            elif event=='death':self.state='dead';self.side_dead=True;p.death_at=self.time;audio.hush();audio.play('defeat');return
            elif event=='complete':
                self.score+=int(max(0,250-self.ltime*1.4));self.save(3);self.state='restoration';self.scene_at=self.time;self.sync_audio();audio.play('victory');return
    def retry(self):
        if self.stats0:self.score,self.kills,self.artifacts,self.ttime,ach,self.echoes,self.alarms=self.stats0;self.achv=set(ach)
        self.start()
    def notify(self,msg,secs=2.5):
        self.msg=str(msg);self.msg_t=secs
    def spark(self,pos,color,count):
        for _ in range(count):
            a=random.random()*math.tau;speed=random.uniform(25,145)
            self.bits.append({'x':pos[0],'y':pos[1],'vx':math.cos(a)*speed,'vy':math.sin(a)*speed,'life':random.uniform(.2,.65),'color':color})
    def award(self,name):
        if name not in self.achv:self.achv.add(name);self.score+=100;self.notify('Achievement unlocked: '+name,3.3)
    def see(self):
        if self.vision.toggle():self.notify('WHISPER VISION — follow spectral traces',2.2);audio.play('clue');self.award('First Whisper')
        elif self.vision.exhausted:self.notify('Whisper energy recovering',1.8)
    def set_gates(self):
        gates=[];p=self.player
        if self.level==0:
            if not self.gate_open and not (self.hero==1 and self.vision.active):gates=[SECRET_GATE]
        else:gates=chapter2.gates(self.ltime,self.stage)
        actors=[(p.pos,23)]+[(e.pos,e.radius) for e in self.enemies if e.alive]
        self.museum.gates=[]
        for coords in gates:
            r=pygame.Rect(coords)
            if not any(r.inflate(2*int(radius),2*int(radius)).collidepoint(pos.x,pos.y) for pos,radius in actors):self.museum.gates.append(r)
    def objective(self):
        if self.level==2:return self.trial.objective()
        if self.level:return chapter2.objective(self)
        if len(self.found)<2:return f'Find clues {len(self.found)}/2  [V: Whisper]'
        if not self.unlocked:return 'Restore the mechanism'
        if not self.got_art:return 'Recover the artifact fragment'
        return 'Reach the revealed exit [E]'
    def nearby(self):
        d=self.museum.data;pos=self.player.pos;nodes=[]
        for i,clue in enumerate(d['clues']):
            if i not in self.found and (not clue.get('hidden') or i in self.revealed):nodes.append((dist(pos,clue['at']),'clue',i))
        if self.level and self.stage<3:nodes.append((dist(pos,d['nodes'][self.stage]),'station',self.stage))
        elif not self.unlocked:nodes.append((dist(pos,d['console']),'console',0))
        if self.vision.active and not self.echo_got:nodes.append((dist(pos,d['echo']),'echo',0))
        if self.level==0 and self.hero==2 and not self.gate_open:nodes.append((dist(pos,(825,700)),'seal',0))
        if self.unlocked and not self.got_art:nodes.append((dist(pos,d['artifact']),'artifact',0))
        if self.got_art:nodes.append((dist(pos,d['exit']),'exit',0))
        nodes.sort()
        return nodes[0] if nodes and nodes[0][0]<100 else None
    def interact(self):
        node=self.nearby()
        if not node:return self.notify('Move closer to a glowing object, then press E.',1.9)
        _,kind,index=node;data=self.museum.data
        if kind=='station':
            self.stage+=1;self.score+=150
            self.spark(data['nodes'][index],TEAL,35);audio.play('mechanism')
            q=((1800,1610),(850,1220),(1700,780))[index]
            self.enemies.append(Enemy({'kind':'statue','at':q,'way':[q]},len(self.enemies),self.level,self.diff))
            self.notify(f'POWER {self.stage}/3 — bridge circuit energized!',4)
            if self.stage==3:self.unlocked=True;self.award('Mechanism Master')
            self.set_gates()
        elif kind=='clue':
            self.found.add(index);self.score+=60;c=data['clues'][index]
            self.notify(f"{c['title']}: {c['text']}",5);audio.play('clue')
        elif kind=='console':
            if self.unlocked:self.notify('The lock is already open.',2)
            elif len(self.found)<2:self.notify('The seal requires BOTH clue plaques before it can be solved.',3);audio.play('error')
            else:self.state='puzzle';self.perr='';audio.play('click')
        elif kind=='echo':
            self.echo_got=True;self.echoes+=1;self.score+=150
            self.player.hp=min(self.player.max_hp,self.player.hp+25)
            self.award('Memory Keeper');self.spark(data['echo'],TEAL,25);audio.play('whisper')
            self.mood.say('Curator — spectral memory',immersion.ECHO_LINES[self.level],self.ltime,6)
        elif kind=='seal':self.gate_open=True;self.set_gates();self.award('Seal Breaker');audio.play('unlock')
        elif kind=='artifact':
            self.got_art=True;self.artifacts+=1;self.score+=500
            self.player.hp=min(self.player.max_hp,self.player.hp+45);self.player.ammo=self.player.max_ammo
            self.notify('ARTIFACT RECOVERED! Health and pulse charges restored.',3.7);audio.play('artifact');self.spark(data['artifact'],GOLD,38)
            self.mood.say(AGENTS[self.hero]['name'],immersion.HERO_LINES[self.hero][1],self.ltime,4.5)
            if self.level==1:
                self.escape_t=chapter2.escape_time(self.diff);self.warned=False;self.notify('OVERLOAD! Reach the exit before time runs out!',4);audio.play('alert')
            self.set_gates()
        elif kind=='exit':
            self.score+=int(max(0,250-self.ltime*1.4))
            if self.level==0 and self.alarms==0:self.award('Silent Infiltrator')
            self.save(self.level+1);self.state='level_done';self.sync_audio();audio.play('victory')
    def check_puzzle(self):
        if self.state!='puzzle' or self.unlocked or len(self.found)!=2:return
        if puzzles.solved(self.museum.data['mechanism'],self.pvals):
            self.unlocked=True;self.state='play';self.score+=300
            self.award('Mechanism Master');self.notify('Mechanism unlocked! Find the glowing artifact.',3.5)
            audio.play('unlock');self.spark(self.museum.data['console'],TEAL,26)
        else:self.perr='Not restored yet. Try again.';audio.play('error')
    def hurt_hero(self,damage):
        p=self.player
        if self.state!='play' or p.hp<=0 or p.invuln>0 or p.shield>0:return
        p.hp=max(0,p.hp-damage);p.invuln=.75;p.htime=.24;self.dmg_txt.append([p.pos.x,p.pos.y-85,'-'+str(damage),.7])
        audio.play('hurt');self.spark(p.pos,PINK,13)
        if p.hp<=0:
            self.state='dead';p.death_at=self.time;p.walking=False;p.atime=0.;p.htime=0.;p.melee_aim=None;p.dtime=0.;self.vision.active=False
            audio.hush();audio.play('defeat')
    def revive(self):
        if self.state!='dead' or self.lives<=0:return
        self.lives-=1;p=self.player
        if self.side_dead:
            self.trial.revive(max(45,int(p.max_hp*.65)));p.hp=self.trial.hp;p.ammo=self.trial.ammo;self.escape_t=self.trial.escape
            self.scene_at=self.time;self.state='revival';audio.hush();audio.play('revival');return
        if self.escape_t is not None:p.pos=V(self.museum.data['artifact']);self.escape_t=chapter2.escape_time(self.diff);self.warned=False
        else:p.pos=V(self.museum.data['start'])
        p.hp=max(45,int(p.max_hp*.65));p.ammo=p.max_ammo
        p.invuln=2.;p.shield=0.;p.dtime=0.;p.atime=0.;p.htime=0.;p.melee_aim=None;p.walking=False;p.sdir='down';self.bullets.clear()
        self.camera=V(clamp(p.pos.x-W/2,0,WORLD_W-W),clamp(p.pos.y-VIEW_H/2,0,WORLD_H-VIEW_H))
        self.scene_at=self.time;self.state='revival';audio.hush();audio.play('revival')
    def mouse(self):
        m=pygame.mouse.get_pos();return V(m[0]+self.camera.x,m[1]-HUD+self.camera.y)
    def move_p(self,vel,dt):
        p=self.player;bodies=[(e.pos.x,e.pos.y,e.radius*.70) for e in self.enemies if e.alive];steps=max(1,math.ceil(V(vel).length()*dt/6))
        for _ in range(steps):
            x,y=p.pos;nx,ny=self.museum.move(p.pos,vel,dt/steps,17)
            if can_move((x,y),(nx,y),bodies):x=nx
            if not self.museum.blocked(x,ny,17) and can_move((x,y),(x,ny),bodies):y=ny
            p.pos.update(x,y)
    def shoot_at(self,spread=0,damage=None):
        p=self.player
        if p.melee_aim is not None:return False
        if p.ammo<=0:self.notify('Out of pulse charges. They regenerate over time.',1.8);audio.play('error');return False
        if spread==0 and p.shoot_cd>0:return False
        d=self.mouse()-p.pos
        if d.length_squared()<5:d=p.face.copy()
        ang=math.atan2(d.y,d.x);p.sdir=face_to(d.x,d.y,p.sdir);p.action='shoot';p.atime=p.adur=.22
        offsets=[-.18,0,.18] if spread else [0]
        if p.ammo<len(offsets):self.notify('Need 3 pulse charges for the triple shot.',1.5);return False
        p.ammo-=len(offsets);p.shoot_cd=mode(self.diff).fire_delay
        for a in offsets:
            v=V(math.cos(ang+a),math.sin(ang+a))*590
            self.bullets.append({'x':p.pos.x,'y':p.pos.y-8,'vx':v.x,'vy':v.y,'dmg':damage or p.damage,'owner':'player','ttl':1.25,'color':TEAL})
        p.noise=1.0;self.spark(p.pos,TEAL,5);audio.play('shoot');return True
    def melee_at(self):
        p=self.player
        if p.melee_cd>0:return
        p.melee_cd=.65;p.noise=.65;audio.play('melee');aim=self.mouse()-p.pos
        if aim.length_squared()<1:aim=p.face.copy()
        aim=aim.normalize();p.sdir=face_to(aim.x,aim.y,p.sdir);p.action='melee';p.atime=p.adur=.38;p.melee_aim=aim
    def melee_hit(self):
        p=self.player;aim=p.melee_aim;p.melee_aim=None;origin=p.pos
        if aim is None:return
        touched=False
        for e in self.enemies:
            if e.alive and e.pos.distance_to(origin)<103 and self.museum.line_clear(origin,e.pos):
                f=e.pos-origin
                if f.length_squared()==0 or f.normalize().dot(aim)>-.2:e.damage(int(p.damage*.85)+12,self);touched=True
        self.spark(origin+aim*32,GOLD,12)
        if not touched:self.notify('Melee: strike nearby enemies facing your cursor.',1.2)
    def skill(self):
        p=self.player
        if p.skill_cd>0:return self.notify(f'Special ability cooling down: {p.skill_cd:.1f}s',1.4)
        if self.hero==0:
            if self.shoot_at(1,int(p.damage*1.4)):p.skill_cd=4.2;self.notify('PRECISION TRIPLE PULSE!',1.2)
        elif self.hero==1:
            d=self.mouse()-p.pos
            if d.length_squared()<5:d=p.face.copy()
            if d.length_squared():d=d.normalize()
            p.sdir=face_to(d.x,d.y,p.sdir);p.dash_vec=d*580;p.dtime=.30;p.action='dash';p.atime=p.adur=.30;p.invuln=.8;p.skill_cd=5.5
            audio.play('dash');self.notify('SHADOW DASH!',1.1)
        else:p.shield=3.2;p.skill_cd=9.5;audio.play('shield');self.notify('AEGIS WARD: absorb incoming attacks!',1.7)
    def dodge_at(self):
        p=self.player
        if p.dodge_cd>0:return
        v=axis(pygame.key.get_pressed())
        if v.length_squared()<.1:v=p.face.copy()
        if v.length_squared()>0:v=v.normalize()
        p.sdir=face_to(v.x,v.y,p.sdir);p.dash_vec=v*560;p.dtime=.24;p.action='dash';p.atime=p.adur=.24;p.invuln=.45;p.dodge_cd=3.0
        audio.play('dash');self.spark(p.pos,TEAL,16)
    def fire(self,pos,target,damage,speed):
        d=V(target)-V(pos)
        if d.length_squared()<1:return
        v=d.normalize()*speed
        self.bullets.append({'x':pos.x,'y':pos.y-9,'vx':v.x,'vy':v.y,'dmg':damage,'owner':'enemy','ttl':2.1,'color':(244,132,116)});audio.play('enemy_shot')
    def sync_audio(self):
        boss=bool(self.level==2 and self.trial and self.trial.boss_alive)
        audio.music(soundtrack('play' if self.state=='platform' and boss else self.state,boss))
        audio.ambience('silence' if self.state=='platform' and (boss or self.restored) else soundscape(self.state,self.level,boss,self.restored,self.help_back))
    def update(self,dt):
        self.time+=dt;self.sync_audio();audio.step(dt)
        if self.state in ('intro','awakening','restoration','revival'):
            if self.state=='revival' and self.time-self.scene_at>=2.6:self.next_scene()
            return
        if self.state=='platform':
            k=pygame.key.get_pressed();mx,my=pygame.mouse.get_pos()
            self.update_side(dt,int(k[pygame.K_d] or k[pygame.K_RIGHT])-int(k[pygame.K_a] or k[pygame.K_LEFT]),bool(k[pygame.K_SPACE] or k[pygame.K_w] or k[pygame.K_UP]),bool(k[pygame.K_e] or k[pygame.K_f]),
                bool(pygame.mouse.get_pressed()[0]),bool(k[pygame.K_x]),bool(k[pygame.K_q]),bool(k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT]),bool(k[pygame.K_v]),(mx+self.side_cam,my))
            return
        if self.state!='play':return
        self.ltime+=dt;self.ttime+=dt;p=self.player
        if self.escape_t is not None:
            self.escape_t=max(0,self.escape_t-dt)
            if self.escape_t<=0:p.invuln=0;p.shield=0;self.hurt_hero(p.hp);self.notify('The escape route collapsed!',4);return
            if self.escape_t<=10 and not self.warned:self.warned=True;audio.play('alert');self.notify('TEN SECONDS — KEEP MOVING!',3)
        if self.mood.enter(self.museum.data['rooms'],p.pos,self.level,AGENTS[self.hero]['name'],self.ltime):audio.play(('creak','mechanism','whisper')[self.level])
        self.vision.step(dt,AGENTS[self.hero]['id']);self.set_gates()
        self.alarm_t=max(0,self.alarm_t-dt)
        if self.vision.active:
            p.noise=max(p.noise,.58 if self.hero==1 else .85)
            for i,c in enumerate(self.museum.data['clues']):
                if dist(p.pos,c['at'])<(440 if self.hero==0 else 290):self.revealed.add(i)
        if self.level==0 and self.alarm_t<=0:
            for x,y,offset in CAMERAS:
                if in_cone((x,y),p.pos,scan_angle(self.ltime,offset)) and self.museum.line_clear((x,y),p.pos):
                    self.alarm_t=5;self.alarms+=1;self.notify('SECURITY ALARM — guards alerted!',2.6);audio.play('alert')
                    for e in self.enemies:
                        if e.alive and e.pos.distance_to(p.pos)<650:e.alert(p.pos)
                    break
        self.msg_t=max(0,self.msg_t-dt)
        for nm in ('invuln','shield','shoot_cd','melee_cd','skill_cd','dodge_cd','atime','htime','dtime'):setattr(p,nm,max(0,getattr(p,nm)-dt))
        if p.melee_aim is not None and p.atime<=.20:self.melee_hit()
        p.charge_cd+=dt
        if p.charge_cd>mode(self.diff).recharge and p.ammo<p.max_ammo:p.ammo+=1;p.charge_cd=0
        p.noise=max(0,p.noise-1.1*dt);keys=pygame.key.get_pressed();move=axis(keys)
        p.walking=move.length_squared()>0
        if p.dtime>0:
            self.move_p(p.dash_vec,dt);p.walking=True;p.wclock+=dt*14
            if int(self.time*60)%3==0:self.spark(p.pos,TEAL,2)
        elif p.walking:
            move=move.normalize();p.face=move.copy()
            if p.atime<=0:p.sdir=face_to(move.x,move.y,p.sdir)
            old=p.pos.copy();sneak=keys[pygame.K_c];self.move_p(move*p.speed*(.52 if sneak else 1.),dt)
            p.noise=max(p.noise,.05 if sneak else .28)
            p.walking=p.pos.distance_squared_to(old)>1e-6
            if p.walking:p.wclock+=dt*8*(.7 if sneak else 1)
            p.step_t-=dt
            if p.step_t<=0:
                if not sneak and p.walking:audio.play('footstep')
                p.step_t=.33 if sneak else .24
        if pygame.mouse.get_pressed()[0] and p.shoot_cd<=0 and pygame.mouse.get_pos()[1]>=HUD:self.shoot_at()
        goal=V(clamp(p.pos.x-W/2,0,WORLD_W-W),clamp(p.pos.y-VIEW_H/2,0,WORLD_H-VIEW_H))
        self.camera+=(goal-self.camera)*min(1,dt*7.8)
        for e in self.enemies:
            old=e.pos.copy();e.update(dt,self)
            if self.state=='dead':return
            if e.alive and not can_move(old,e.pos,[(p.pos.x,p.pos.y,17)],e.radius*.70):e.pos=old
            moved=e.pos-old;e.walking=moved.length_squared()>1e-6
            if e.walking:
                if e.atime<=0:e.sdir=face_to(moved.x,moved.y,e.sdir)
                e.wclock+=dt*(8 if e.state=='CHASE' else 4)
        for b in self.bullets[:]:
            b['ttl']-=dt;b['x']+=b['vx']*dt;b['y']+=b['vy']*dt
            if b['ttl']<=0 or self.museum.blocked(b['x'],b['y'],7):self.bullets.remove(b);continue
            if b['owner']=='player':
                for e in self.enemies:
                    if e.alive and dist((b['x'],b['y']),e.pos)<e.radius+6:e.damage(b['dmg'],self,True);self.bullets.remove(b);break
            elif dist((b['x'],b['y']),p.pos)<25:
                self.hurt_hero(b['dmg'])
                if b in self.bullets:self.bullets.remove(b)
                if self.state=='dead':return
        for lab in self.dmg_txt[:]:
            lab[1]-=dt*44;lab[3]-=dt
            if lab[3]<=0:self.dmg_txt.remove(lab)
        self.hazard_t=max(0,self.hazard_t-dt)
        if self.level==1:
            for cx,cy in chapter2.PENDULUMS:
                a=math.sin(self.ltime*1.6+cx)*1.05
                if dist(p.pos,(cx+math.sin(a)*115,cy+math.cos(a)*115))<35 and self.hazard_t<=0:
                    self.hurt_hero(12);self.hazard_t=1.2;self.notify('Avoid the swinging pendulum!',1.6)
        for bit in self.bits[:]:
            bit['x']+=bit['vx']*dt;bit['y']+=bit['vy']*dt;bit['life']-=dt
            if bit['life']<=0:self.bits.remove(bit)
    def act(self, action):
        audio.play('click')
        if action=='new':self.state='select'
        elif action=='continue':self.load_game()
        elif action.startswith('agent:'):self.hero=int(action.split(':')[1])
        elif action.startswith('difficulty:'):
            key=action.split(':',1)[1]
            if key in MODES and self.state=='select':self.diff=key
        elif action in ('begin','restart_all'):self.new_game()
        elif action=='enter':self.start()
        elif action=='scene_continue':self.next_scene()
        elif action=='menu':self.state='menu';self.back='play';audio.ambience('silence');audio.music('silence')
        elif action=='help':
            self.help_back=self.state
            self.state='help'
        elif action=='close_help':self.state=self.help_back
        elif action=='journal':self.state='journal'
        elif action=='settings':self.state='settings'
        elif action.startswith('mix:') and self.state=='settings':audio.set_mix(action.split(':',1)[1])
        elif action=='audio':audio.toggle()
        elif action=='quit':self.running=False
        elif action=='pause':self.back='platform' if self.state=='platform' else 'play';self.state='pause'
        elif action=='resume':self.state=self.back
        elif action=='restart_level':self.retry()
        elif action=='confirm_restart':self.state='confirm_restart'
        elif action=='next':self.level+=1;self.state='brief'
        elif action=='revive':self.revive()
        elif action=='close_puzzle':self.state='play'
        elif action=='confirm_puzzle':self.check_puzzle()
        elif action.startswith('puz:'):
            _,slot,delta=action.split(':');slot=int(slot);self.slot=slot
            if 0<=slot<len(self.pvals):puzzles.apply(self.museum.data['mechanism'],self.pvals,slot,int(delta));audio.play('puzzle');self.perr=''
        elif action=='toggle_map':self.show_map=not self.show_map
    def events(self):
        for event in pygame.event.get():
            if event.type==pygame.QUIT:self.running=False
            elif event.type==pygame.KEYDOWN:
                k=event.key
                if self.state=='platform':
                    if k in (pygame.K_ESCAPE,pygame.K_p):self.act('pause')
                elif self.state=='play':
                    if k in (pygame.K_ESCAPE,pygame.K_p):self.act('pause')
                    elif k in (pygame.K_e,pygame.K_f):self.interact()
                    elif k==pygame.K_SPACE:self.melee_at()
                    elif k==pygame.K_q:self.skill()
                    elif k in (pygame.K_LSHIFT,pygame.K_RSHIFT):self.dodge_at()
                    elif k==pygame.K_j:self.act('journal')
                    elif k==pygame.K_h:self.act('help')
                    elif k==pygame.K_m:self.act('toggle_map')
                    elif k==pygame.K_v:self.see()
                elif self.state in ('intro','awakening','restoration'):
                    if k in (pygame.K_RETURN,pygame.K_SPACE):self.next_scene()
                elif self.state=='puzzle':
                    if k in (pygame.K_ESCAPE,pygame.K_p):self.act('close_puzzle')
                    elif k in (pygame.K_LEFT,pygame.K_a):self.slot=(self.slot-1)%len(self.pvals)
                    elif k in (pygame.K_RIGHT,pygame.K_d,pygame.K_TAB):self.slot=(self.slot+1)%len(self.pvals)
                    elif k in (pygame.K_UP,pygame.K_w):self.act(f'puz:{self.slot}:1')
                    elif k in (pygame.K_DOWN,pygame.K_s):self.act(f'puz:{self.slot}:-1')
                    elif k in (pygame.K_RETURN,pygame.K_KP_ENTER):self.check_puzzle()
                    elif pygame.K_1<=k<=pygame.K_3:self.slot=min(k-pygame.K_1,len(self.pvals)-1)
                elif self.state in ('pause','journal','help','confirm_restart'):
                    if k in (pygame.K_ESCAPE,pygame.K_p):self.state=self.help_back if self.state=='help' else self.back if self.player else 'menu'
                elif self.state=='dead':
                    if self.time-self.player.death_at>=1.15:
                        if k==pygame.K_r:self.act('restart_level')
                        elif k==pygame.K_RETURN:self.revive()
                elif self.state=='brief':
                    if k in (pygame.K_RETURN,pygame.K_SPACE):self.act('enter')
                elif self.state=='select':
                    if pygame.K_1<=k<=pygame.K_3:self.diff=list(MODES)[k-pygame.K_1]
                    elif k in (pygame.K_LEFT,pygame.K_a):self.hero=(self.hero-1)%3
                    elif k in (pygame.K_RIGHT,pygame.K_d):self.hero=(self.hero+1)%3
                    elif k==pygame.K_RETURN:self.act('begin')
                    elif k==pygame.K_ESCAPE:self.act('menu')
                elif self.state=='settings':
                    if k==pygame.K_ESCAPE:self.act('menu')
                elif self.state=='level_done':
                    if k==pygame.K_RETURN:self.act('next')
                elif self.state in ('menu','victory'):
                    if k==pygame.K_ESCAPE:self.running=False
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                clicked=False
                for r,act,active in reversed(self.buttons):
                    if active and r.collidepoint(event.pos):self.act(act);clicked=True;break
                if not clicked and self.state=='play' and event.pos[1]>HUD:self.shoot_at()
        self.buttons=[]
    def ui(self,rect,label,action,primary=False,active=True):
        r=pygame.Rect(rect)
        hovered=button(window,r,label,primary,active)
        if self.state in ('intro','awakening','restoration','brief','help','victory'):
            for xx in (r.left+8,r.right-8):cy=r.centery;pygame.draw.polygon(window,GOLD,[(xx,cy-3),(xx+3,cy),(xx,cy+3),(xx-3,cy)])
        self.buttons.append((r,action,active))
        if hovered and self.hover != action:
            self.hover=action
            audio.play('hover')
        return r
    def draw_menu(self):
        window.blit(res.art('approved_menu.jpg'),(0,0))
        for i,(action,active) in enumerate((('new',True),('continue',bool(self.saved)),('settings',True),('quit',True))):
            r=pygame.Rect(445,328+i*60,260,51);self.buttons.append((r,action,active))
            if r.collidepoint(pygame.mouse.get_pos()) and active:
                pygame.draw.rect(window,(255,217,139),r,2,border_radius=14)
                if self.hover!=action:self.hover=action;audio.play('hover')
            if not active:dim=pygame.Surface(r.size,pygame.SRCALPHA);dim.fill((4,8,13,92));window.blit(dim,r.topleft)
    def draw_settings(self):
        window.blit(res.art('scene_0.jpg'),(0,0))
        panel(window,pygame.Rect(260,79,600,562),(13,20,30),GOLD,alpha=248)
        res.text(window,'SETTINGS',(560,121),42,GOLD,True,True,anchor='center')
        res.text(window,'Sound and controls',(560,175),18,MUTED,anchor='center')
        for i,(label,key) in enumerate((('MUSIC','music'),('AMBIENCE','ambience'),('SOUND EFFECTS','effects'))):
            self.ui((341,218+i*65,438,50),f'{label}: {round(getattr(audio,key+"_volume")*100)}%', 'mix:'+key)
        self.ui((341,425,438,48),f'MASTER AUDIO: {"ON" if audio.enabled else "OFF"}','audio')
        self.ui((341,483,438,48),'HOW TO PLAY','help')
        self.ui((341,559,438,50),'BACK TO MAIN MENU','menu',True)
    def draw_select(self):
        window.blit(res.art('scene_0.jpg'),(0,0))
        self.header('CHOOSE YOUR OPERATIVE',mode(self.diff).description)
        for i,(key,d) in enumerate(MODES.items()):self.ui((292+i*180,99,172,31),d.name.upper(),f'difficulty:{key}',key==self.diff)
        for i,a in enumerate(AGENTS):
            x=36+i*366;r=pygame.Rect(x,135,344,458)
            chosen=i==self.hero
            panel(window,r,(26,37,60) if chosen else (19,27,46),a['color'] if chosen else (96,102,120),alpha=247)
            res.text(window,a['role'],(x+172,164),16,a['color'],bold=True,anchor='center')
            art=res.sprites[a['id']][0]
            big=pygame.transform.smoothscale(art,(187,210))
            pygame.draw.rect(window,(12,21,35),(x+65,188,214,220),border_radius=70)
            pygame.draw.rect(window,a['color'],(x+65,188,214,220),2,border_radius=70)
            pygame.draw.rect(window,(113,91,66),(x+71,194,202,208),1,border_radius=65)
            window.blit(big,big.get_rect(center=(x+172,300)))
            res.text(window,a['name'],(x+172,408),31,WHITE,True,True,anchor='center')
            res.text(window,a['descriptor'],(x+172,444),18,MUTED,anchor='center')
            for n,(lab,val,total,col) in enumerate([('HEALTH',a['health'],155,PINK),('SPEED',a['speed'],304,TEAL),('POWER',a['damage'],37,GOLD)]):
                yy=470+n*31
                res.text(window,lab,(x+26,yy),15,MUTED,bold=True)
                bar(window,x+120,yy+1,190,15,val/total,col)
            res.text(window,a['special_desc'],(x+172,563),14,a['color'],anchor='center')
            res.text(window,('V: wider spectral range','V: opens spectral shortcut','E: breaks spectral seal')[i],(x+172,581),13,MUTED,anchor='center')
            self.buttons.append((r,f'agent:{i}',True))
        self.ui((380,620,360,57),'BEGIN THE MISSION','begin',True)
        self.ui((36,628,215,45),'BACK TO MENU','menu')
        res.text(window,'CLICK a character, or use LEFT / RIGHT arrows.',(W//2,698),15,MUTED,anchor='center')
    def header(self,title,subtitle):
        pygame.draw.rect(window,(16,25,44),(0,0,W,105))
        pygame.draw.line(window,GOLD,(38,90),(W-38,90),2)
        res.text(window,title,(W//2,38),36,GOLD,True,True,anchor='center')
        res.text(window,subtitle,(W//2,79),18,MUTED,anchor='center')
    def draw_brief(self):
        window.blit(res.art(('hall_clean.jpg','clock_clean.jpg','sanctum_clean.jpg')[self.level]),(0,0))
        fancy_panel(window,pygame.Rect(115,323,890,328),(12,18,28),GOLD,alpha=226)
        d=LEVELS[self.level]
        res.text(window,d['subtitle'],(W//2,358),17,TEAL,bold=True,anchor='center')
        res.text(window,d['name'],(W//2,403),43,GOLD,True,True,anchor='center',shadow=True)
        for i,line in enumerate(d['story']):res.text(window,line,(W//2,458+i*33),20,WHITE,anchor='center')
        self.ui((407,570,306,55),'ENTER THE GALLERY','enter',True)
        self.ui((36,663,215,38),'MAIN MENU','menu')
        res.text(window,'A/D move  /  SPACE jump  /  X melee  /  V+E seals' if self.level==2 else 'V: Whisper Vision  /  E: interact  /  Q: skill  /  J: journal',(W//2,685),15,WHITE,anchor='center',shadow=True)
    def scr(self,at):
        return (int(at[0]-self.camera.x),int(at[1]-self.camera.y+HUD))
    def draw_actor(self,actor,name,size=None):
        sx,sy=self.scr(actor.pos);direction=actor.sdir
        frame=frame_of(actor.walking,actor.wclock);img=res.dirs[name][direction][frame]
        size=size or (112,126);img=pygame.transform.smoothscale(img,size)
        action=getattr(actor,'atime',0);hit=getattr(actor,'htime',0);dead=getattr(actor,'dead_t',max(0,self.time-getattr(actor,'death_at',self.time)))
        facing={'left':(-1,0),'right':(1,0),'up':(0,-1),'down':(0,1)}[direction];dx,dy=facing
        if getattr(actor,'hp',1)<=0:frac=min(1,dead/.8);img=pygame.transform.rotate(img,80*frac);img.set_alpha(int(255*(1-min(.75,max(0,dead-.8)*.22))))
        elif action>0:
            phase=1-action/max(.01,actor.adur);pulse=math.sin(math.pi*phase)
            if actor.action=='melee':
                img=pygame.transform.rotate(img,(dx or 1)*(-18+38*phase));sx+=dx*int(10*pulse);sy+=dy*int(10*pulse)
                if .2<phase<.9:
                    a=math.atan2(dy,dx);pts=[(sx+math.cos(a-.95+j*.19)*77,sy-28+math.sin(a-.95+j*.19)*77) for j in range(11)]
                    pygame.draw.lines(window,(226,177,91),False,pts,9);pygame.draw.lines(window,WHITE,False,pts,3)
            elif actor.action=='shoot':
                sx-=dx*int(7*pulse);sy-=dy*int(7*pulse)
                if phase<.45:x,y=sx+dx*35,sy-34+dy*25;pygame.draw.circle(window,(116,218,237),(int(x),int(y)),14,3);pygame.draw.circle(window,WHITE,(int(x),int(y)),5)
            elif actor.action=='dash':img=pygame.transform.rotate(img,-dx*13)
        if hit>0:
            phase=1-min(1,hit/.24);rad=int(20+42*phase)
            pygame.draw.ellipse(window,(206,154,100),(sx-rad,sy-rad//3,rad*2,max(8,rad*2//3)),2)
            img=img.copy();img.fill((110,42,32,0),special_flags=pygame.BLEND_RGBA_ADD);sx+=int(math.sin(hit*90)*3)
        if actor.walking and action<=0 and getattr(actor,'hp',1)>0:sy-=int(2+2*math.sin(actor.wclock*math.pi/2))
        pygame.draw.ellipse(window,(20,19,27),(sx-24,sy-8,48,15))
        window.blit(img,img.get_rect(midbottom=(sx,sy+13)))
        if getattr(actor,'windup',0)>0:
            pygame.draw.circle(window,(242,137,96),(sx,sy),79 if actor.attack=='melee' else int(48+actor.windup*35),3)
            if actor.attack=='shot':pygame.draw.line(window,(205,109,84),(sx,sy),self.scr(actor.aim),2)
    def draw_world(self):
        if not self.museum:return
        d=self.museum.data
        view=pygame.Rect(0,HUD,W,VIEW_H)
        window.set_clip(view)
        window.fill((17,21,31),view)
        window.blit(self.museum.surface,(-int(self.camera.x),HUD-int(self.camera.y)))
        if self.level==1:
            for center in chapter2.PENDULUMS:
                x,y=self.scr(center);angle=math.sin(self.ltime*1.6+center[0])*1.05
                tx,ty=x+math.sin(angle)*115,y+math.cos(angle)*115
                pygame.draw.arc(window,(182,127,62),(x-115,y-115,230,230),3.65,5.75,3)
                pygame.draw.line(window,(83,62,49),(x,y),(tx,ty),12);pygame.draw.line(window,GOLD,(x,y),(tx,ty),4)
                pygame.draw.circle(window,(115,74,48),(int(tx),int(ty)),26);pygame.draw.circle(window,(236,176,84),(int(tx),int(ty)),26,4)
                pygame.draw.circle(window,GOLD,(x,y),8)
        immersion.lighting(pygame,window,self,HUD)
        scenes.world_effects(self,pygame,window,res,GOLD,TEAL,WHITE)
        if self.level:chapter2.draw(pygame,window,res,self)
        for i,clue in enumerate(d['clues']):
            if i not in self.found and (not clue.get('hidden') or i in self.revealed):
                x,y=self.scr(clue['at'])
                img=res.art('note.png',(54,58));window.blit(img,img.get_rect(center=(x,y-8)))
                res.text(window,'READ',(x,y+30),13,TEAL,bold=True,anchor='center',shadow=True)
        if self.level==0:
            cx,cy=self.scr(d['console']);col=TEAL if self.unlocked else GOLD
            img=res.art('cabinet.png',(78,112));window.blit(img,img.get_rect(midbottom=(cx,cy+24)))
            res.text(window,'MECHANISM OPEN' if self.unlocked else 'CURATOR LOCK',(cx,cy+38),14,col,bold=True,anchor='center',shadow=True)
        if self.unlocked and not self.got_art:
            x,y=self.scr(d['artifact'])
            img=res.art(f'fragment_{self.level}.png',(102,138));window.blit(img,img.get_rect(midbottom=(x,y+22+int(2*math.sin(self.time*3)))))
            res.text(window,'HEART FRAGMENT',(x,y+39),14,GOLD,bold=True,anchor='center',shadow=True)
        x,y=self.scr(d['exit'])
        if self.got_art:
            img=res.art('exit.png',(102,115));window.blit(img,img.get_rect(midbottom=(x,y+27)))
            res.text(window,'EXIT',(x,y+40),17,(141,237,180),bold=True,anchor='center',shadow=True)
        for enemy in sorted(self.enemies,key=lambda e:e.pos.y):
            if not enemy.alive:
                if enemy.dead_t<4:self.draw_actor(enemy,enemy.kind)
                continue
            if enemy.kind=='guard':
                sx,sy=self.scr(enemy.pos)
                alpha=65 if enemy.state=='PATROL' else 100
                vec=enemy.facing
                ang=math.atan2(vec.y,vec.x)
                rays=[]
                for off in (-.6,.6):
                    a=ang+off
                    rays.append((226+math.cos(a)*225,226+math.sin(a)*225))
                cone=pygame.Surface((452,452),pygame.SRCALPHA)
                pygame.draw.polygon(cone,(245,196,105,alpha) if enemy.state=='PATROL' else (255,93,105,alpha),[(226,226),*rays])
                window.blit(cone,(sx-226,sy-226))
            if enemy.kind=='statue' and enemy.windup<=0 and enemy.atime<=0:
                x1,y1=self.scr(enemy.pos)
                pygame.draw.ellipse(window,(175,112,220),(x1-41,y1-11,82,24),2)
            self.draw_actor(enemy,enemy.kind)
            sx,sy=self.scr(enemy.pos)
            bar(window,sx-34,sy-108,68,10,enemy.hp/enemy.max_hp,PINK if enemy.kind=='guard' else (163,124,219))
            if enemy.state=='CHASE':res.text(window,'!',(sx,sy-125),23,(255,112,113),bold=True,anchor='center')
        for b in self.bullets:
            x,y=self.scr((b['x'],b['y']))
            length=math.hypot(b['vx'],b['vy']) or 1
            tail=(int(x-b['vx']/length*23),int(y-b['vy']/length*23))
            pygame.draw.line(window,shade(b['color'],.7),tail,(x,y),5)
            pygame.draw.circle(window,shade(b['color'],.6),(x,y),10)
            pygame.draw.circle(window,b['color'],(x,y),6)
            pygame.draw.circle(window,WHITE,(x-2,y-2),2)
        p=self.player
        if p.shield>0:
            sx,sy=self.scr(p.pos)
            pygame.draw.circle(window,(124,202,248),(sx,sy-31),64,3)
            pygame.draw.circle(window,(219,246,249),(sx,sy-31),57,1)
        self.draw_actor(p,AGENTS[self.hero]['id'])
        for bit in self.bits:
            x,y=self.scr((bit['x'],bit['y']))
            rad=max(1,int(bit['life']*6))
            pygame.draw.circle(window,bit['color'],(x,y),rad)
        for x,y,t,life in self.dmg_txt:res.text(window,t,self.scr((x,y)),21,PINK if t.startswith('-') else GOLD,bold=True,anchor='center',shadow=True)
        near=self.nearby()
        if near:
            sx,sy=self.scr(p.pos)
            labels={'clue':'READ CLUE','console':'INSPECT LOCK','artifact':'TAKE ARTIFACT','exit':'OPEN EXIT','echo':'READ MEMORY','seal':'BREAK SEAL','station':'ACTIVATE'}
            label=labels[near[1]]
            tip=pygame.Rect(sx-77,sy-150,154,37)
            panel(window,tip,(13,24,36),GOLD,alpha=235)
            res.text(window,f'E  {label}',tip.center,15,WHITE,bold=True,anchor='center')
        window.set_clip(None)
        window.blit(VIGNETTE,(0,HUD))
        self.draw_hud()
        if self.state=='play':immersion.dialogue(pygame,window,res,panel,self,GOLD,WHITE,HUD)
        if self.ltime<.55:fade=pygame.Surface((W,H),pygame.SRCALPHA);fade.fill((9,13,25,int(230*(1-self.ltime/.55))));window.blit(fade,(0,0))
    def draw_hud(self):
        p=self.player;a=AGENTS[self.hero]
        pygame.draw.rect(window,(12,18,33),(0,0,W,HUD))
        pygame.draw.line(window,GOLD,(0,HUD-2),(W,HUD-2),2)
        portrait=pygame.transform.smoothscale(res.sprites[a['id']][0],(65,71))
        window.blit(portrait,(9,1))
        res.text(window,a['name'],(74,9),20,GOLD,True,True)
        bar(window,75,38,214,17,p.hp/p.max_hp,PINK,f'{int(p.hp)} / {p.max_hp} HP')
        res.text(window,f'PULSE {p.ammo}/{p.max_ammo}',(312,10),19,TEAL,bold=True)
        res.text(window,f'Q: {a["special"]}',(312,39),15,MUTED)
        bar(window,475,39,98,12,1-p.skill_cd/(9.5 if self.hero==2 else 5.5),(142,204,145))
        res.text(window,f'SCORE {self.score}',(484,10),19,GOLD,bold=True)
        res.text(window,f'ARTIFACTS {self.artifacts}/3',(635,10),19,WHITE,bold=True)
        res.text(window,f'L{self.level+1}/3 · {mode(self.diff).name.upper()}',(640,39),12,MUTED)
        self.ui((891,14,107,43),'RESTART','confirm_restart')
        self.ui((1007,14,101,43),'PAUSE','pause',True)
        pygame.draw.rect(window,(13,21,33),(0,H-42,W,42))
        pygame.draw.line(window,GOLD,(0,H-42),(W,H-42),1)
        res.text(window,'OBJECTIVE: '+self.objective(),(18,H-33),16,GOLD,bold=True)
        res.text(window,'V vision  ·  E interact  ·  Q skill  ·  J journal',(W-15,H-31),14,MUTED,anchor='topright')
        res.text(window,'WHISPER [V]',(780,9),13,TEAL,bold=True)
        bar(window,780,30,96,13,self.vision.energy/100,TEAL)
        if self.msg_t>0:
            sw=min(W-150,max(450,15*len(self.msg)))
            r=pygame.Rect(W//2-sw//2,88,int(sw),48)
            panel(window,r,(21,32,51),TEAL,alpha=242)
            size=15 if len(self.msg)>90 else 18
            while size>12 and res.font(size,False,True).size(self.msg)[0]>r.w-24:size-=1
            res.text(window,self.msg,r.center,size,WHITE,bold=True,anchor='center')
        if self.level:chapter2.hud(pygame,window,res,self)
        if self.show_map:self.draw_minimap()
    def draw_minimap(self):
        r=pygame.Rect(W-188,H-178,171,124)
        layer=pygame.Surface(r.size,pygame.SRCALPHA)
        pygame.draw.rect(layer,(12,20,37,205),layer.get_rect(),border_radius=8)
        pygame.draw.rect(layer,GOLD,layer.get_rect(),1,border_radius=8)
        window.blit(layer,r.topleft)
        res.text(window,'MUSEUM MAP  [M]',(r.x+9,r.y+8),14,MUTED,bold=True)
        iw,ih=148,87
        def plot(pos,color,size=4):
            xx=int(r.x+11+pos[0]/WORLD_W*iw)
            yy=int(r.y+30+pos[1]/WORLD_H*ih)
            pygame.draw.circle(window,color,(xx,yy),size)
        for kind,o in self.museum.objects:
            if kind=='wall':pygame.draw.rect(window,(125,111,92),(int(r.x+11+o.x/WORLD_W*iw),int(r.y+30+o.y/WORLD_H*ih),max(1,int(o.w/WORLD_W*iw)),max(1,int(o.h/WORLD_H*ih))))
        for i,cl in enumerate(self.museum.data['clues']):
            if i not in self.found and (not cl.get('hidden') or i in self.revealed):plot(cl['at'],TEAL,3)
        if self.level:plot(chapter2.target(self),GOLD,5)
        elif not self.got_art:plot(self.museum.data['console'],GOLD,4)
        if self.got_art:plot(self.museum.data['exit'],(92,235,170),5)
        for e in self.enemies:
            if e.alive:plot(e.pos,(235,97,112),3)
        plot(self.player.pos,WHITE,5)
    def draw_dim(self,alpha=180):
        shade_s=pygame.Surface((W,H),pygame.SRCALPHA)
        shade_s.fill((5,9,20,alpha))
        window.blit(shade_s,(0,0))
    def draw_help(self):
        window.blit(res.art('hall_clean.jpg'),(0,0));self.draw_dim(150)
        self.header('HOW TO PLAY','A complete museum adventure — three galleries and a final Keeper')
        fancy_panel(window,pygame.Rect(110,122,900,494),(13,21,35),GOLD)
        lines=[('MOVEMENT','W / A / S / D or arrows — Level III: A/D and SPACE to jump'),('QUIET STEPS','Hold C to sneak, avoid a guard hearing you'),('PULSE SHOTS','Aim with mouse; LEFT CLICK or hold to shoot'),
            ('CLOSE COMBAT','SPACE in galleries I–II; X in gallery III — close strike'),('SPECIAL ABILITY','Q — operative-specific skill, with a cooldown'),('DODGE','SHIFT — evade danger briefly; cooldown applies'),
            ('INTERACT','E or F — plaques, stations, seals, artifacts and exits'),('JOURNAL','J — review clues or the current chapter objective'),('WHISPER VISION','V — reveal clues, memories and activate ritual seals'),('PAUSE','P or ESC or the PAUSE button; resume or restart')]
        for i,(label,desc) in enumerate(lines):
            y=154+i*42
            res.text(window,label,(143,y),17,GOLD,bold=True)
            res.text(window,desc,(346,y),19,WHITE)
        res.text(window,'Investigate, restore the machinery, then survive the ritual and the Keeper.',(W//2,586),17,TEAL,bold=True,anchor='center')
        self.ui((395,633,330,56),'BACK','close_help',True)
    def draw_journal(self):
        self.draw_dim(214)
        panel(window,pygame.Rect(105,108,910,530),(22,29,45),GOLD)
        res.text(window,'THE CURATOR\'S JOURNAL',(W//2,164),38,GOLD,True,True,anchor='center')
        res.text(window,LEVELS[self.level]['name'],(W//2,208),22,TEAL,anchor='center')
        if self.level:
            for i,line in enumerate(LEVELS[self.level]['story']):res.text(window,line,(W//2,285+i*48),19,WHITE,anchor='center')
            res.text(window,self.objective(),(W//2,480),22,TEAL,bold=True,anchor='center')
        for i,clue in enumerate(self.museum.data['clues']):
            y=268+i*136
            panel(window,pygame.Rect(145,y,830,116),(31,38,55),TEAL if i in self.found else (101,104,112),alpha=244)
            res.text(window,clue['title'] if i in self.found else 'UNDISCOVERED CLUE',(170,y+18),20,GOLD,bold=True)
            if i in self.found:res.text(window,clue['text'],(170,y+58),19,WHITE)
            else:res.text(window,'Use V near spectral traces to reveal the hidden inscription.',(170,y+58),19,MUTED)
        self.ui((411,642,300,56),'RETURN TO GAME','resume',True)
    def draw_puzzle(self):
        puzzles.draw(self,pygame,window,res,panel,GOLD,TEAL,WHITE,MUTED,PINK)
    def draw_pause(self):
        self.draw_dim(208)
        panel(window,pygame.Rect(339,80,442,592),(19,28,47),GOLD)
        res.text(window,'PAUSED',(W//2,145),48,GOLD,True,True,anchor='center')
        res.text(window,'The museum waits for your next move.',(W//2,195),18,MUTED,anchor='center')
        for i,(name,act,prim) in enumerate([('RESUME','resume',True),('RESTART THIS LEVEL','restart_level',False),('RESTART FROM BEGINNING','confirm_restart',False),('HOW TO PLAY','help',False),(f'AUDIO: {"ON" if audio.enabled else "OFF"}','audio',False),('MAIN MENU','menu',False),]):
            self.ui((382,237+i*66,356,50),name,act,prim)
        res.text(window,'Press P or ESC to resume instantly.',(W//2,646),16,MUTED,anchor='center')
    def draw_confirm(self):
        self.draw_dim(220)
        panel(window,pygame.Rect(258,206,604,325),(24,29,47),PINK)
        res.text(window,'RESTART ADVENTURE?',(W//2,266),38,PINK,True,True,anchor='center')
        res.text(window,'This resets all three galleries, score and collected artifacts.',(W//2,325),19,WHITE,anchor='center')
        res.text(window,'Your current checkpoint will also be replaced.',(W//2,354),17,MUTED,anchor='center')
        self.ui((300,430,246,61),'CANCEL','resume')
        self.ui((570,430,246,61),'START AGAIN','restart_all',True)
    def draw_dead(self):
        scenes.defeat(self,pygame,window,res,panel,AGENTS,GOLD,WHITE,MUTED)
    def draw_done(self):
        self.draw_dim(206)
        panel(window,pygame.Rect(262,120,596,490),(24,33,51),GOLD)
        res.text(window,'GALLERY COMPLETE!',(W//2,190),43,GOLD,True,True,anchor='center')
        res.text(window,'*  *  *',(W//2,251),38,(247,214,121),True,anchor='center')
        res.text(window,LEVELS[self.level]['name'],(W//2,301),27,WHITE,True,anchor='center')
        for i,line in enumerate([f'Total score: {self.score}',f'Artifact fragments: {self.artifacts}/3',f'Enemies defeated: {self.kills}',f'Time in gallery: {int(self.ltime)//60:02d}:{int(self.ltime)%60:02d}',]):
            res.text(window,line,(W//2,342+i*36),21,WHITE,anchor='center')
        res.text(window,'Checkpoint saved automatically.',(W//2,494),17,TEAL,anchor='center')
        self.ui((342,534,436,60),'CONTINUE TO NEXT GALLERY','next',True)
        self.ui((35,647,227,47),'MAIN MENU','menu')
    def next_scene(self):
        if self.state=='intro':self.state='brief'
        elif self.state=='revival':
            self.state='platform' if self.side_dead else 'play';self.side_dead=False;self.player.invuln=2.0
            if self.state=='platform':self.trial.invuln=2.0
            self.notify('A second chance. The Heart still needs you.',3.5)
        elif self.state=='restoration':self.state='victory'
        elif self.state=='awakening':
            self.state='platform';self.player.invuln=2.0;self.trial.invuln=2.0
            self.notify('The sanctum is sealed. Defeat the Keeper!',3.5)
    def draw_victory(self):
        scenes.victory(self,pygame,window,res,fancy_panel,AGENTS,GOLD,WHITE,MUTED)
    def draw(self):
        self.hover=None if not pygame.Rect(0,0,W,H).collidepoint(pygame.mouse.get_pos()) else self.hover
        if self.state in ('intro','awakening','restoration'):scenes.scene(self,pygame,window,res,fancy_panel,AGENTS,GOLD,WHITE,MUTED);return
        if self.state=='victory':self.draw_victory();return
        if self.state=='platform':chapter3.draw(self,pygame,window,res,GOLD,WHITE,TEAL);return
        if self.state in ('pause','help','confirm_restart') and self.back=='platform':
            chapter3.draw(self,pygame,window,res,GOLD,WHITE,TEAL);self.buttons=[]
            if self.state=='pause':self.draw_pause()
            elif self.state=='help':self.draw_help()
            else:self.draw_confirm()
            return
        if self.state=='revival':scenes.revival(self,pygame,window,res,panel,AGENTS,GOLD,WHITE,MUTED);return
        if self.state=='dead':
            if self.time-self.player.death_at<1.15 and not self.side_dead:
                self.draw_world();self.buttons=[]
                scenes.fall_overlay(self,pygame,window)
            else:self.draw_dead()
            return
        if self.state=='menu':self.draw_menu();return
        if self.state=='select':self.draw_select();return
        if self.state=='settings':self.draw_settings();return
        if self.state=='brief':self.draw_brief();return
        if self.museum:
            self.draw_world()
            if self.state!='play':self.buttons=[]
        else:window.fill(NIGHT)
        if self.state=='pause':self.draw_pause()
        elif self.state=='puzzle':self.draw_puzzle()
        elif self.state=='journal':self.draw_journal()
        elif self.state=='help':
            self.buttons=[]
            self.draw_help()
        elif self.state=='confirm_restart':self.draw_confirm()
        elif self.state=='dead':self.draw_dead()
        elif self.state=='level_done':self.draw_done()
        elif self.state=='victory':self.draw_victory()

def main():
    game=Game()
    while game.running:
        dt=min(clock.tick(60)/1000,.045)
        game.events()
        game.update(dt)
        game.draw()
        pygame.display.flip()
    pygame.quit()

if __name__=='__main__':main()
