import math
import chapter2
from rules import CAMERAS,scan_angle

def world_effects(g,pg,win,res,gold,teal,white):
    w,h=win.get_size();d=g.museum.data;t=g.ltime
    def at(q):return g.scr(q)
    def mark(q,label,color,r=25):
        x,y=at(q);pg.draw.circle(win,color,(x,y),r+int(3*math.sin(t*4)),2)
        pg.draw.circle(win,(18,30,46),(x,y),r-6)
        res.text(win,label,(x,y),15,color,bold=True,anchor='center',shadow=True)
    if g.level==0:
        for x,y,off in CAMERAS:
            sx,sy=at((x,y));angle=scan_angle(t,off)
            if not (-310<sx<w+310 and -310<sy<h+310):continue
            cone=pg.Surface((610,610),pg.SRCALPHA);color=(245,100,88) if g.alarm_t>0 else (235,199,112)
            pts=[(305,305)]+[(305+300*math.cos(angle+v*.06),305+300*math.sin(angle+v*.06)) for v in range(-6,7)]
            pg.draw.polygon(cone,(*color,45),pts);win.blit(cone,(sx-305,sy-305))
            pg.draw.circle(win,(25,29,38),(sx,sy),14);pg.draw.circle(win,color,(sx,sy),12,2)
            pg.draw.line(win,color,(sx,sy),(sx+22*math.cos(angle),sy+22*math.sin(angle)),6)
        if g.hero==2 and not g.gate_open:mark((825,700),'E',gold,22)
    if g.level==1:
        for kind,r in g.museum.objects:
            if kind!='gear':continue
            x,y=at(r.center);rad=min(r.w,r.h)//2-13
            if not (-rad<x<w+rad and -rad<y<h+rad):continue
            wheel=res.art('wheel.png',(rad,rad));rot=pg.transform.rotate(wheel,-t*27)
            win.blit(rot,rot.get_rect(center=(x,y)))
    for r in g.museum.gates:
        x,y=at(r.topleft);rr=pg.Rect(x,y,r.w,r.h);color=gold
        pg.draw.rect(win,(23,27,42),rr,border_radius=5);pg.draw.rect(win,color,rr,3,border_radius=5)
        if r.w>r.h:
            for xx in range(x+10,x+r.w-5,15):pg.draw.line(win,color,(xx,y+6),(xx,y+r.h-6),3)
        else:
            for yy in range(y+10,y+r.h-5,15):pg.draw.line(win,color,(x+5,yy),(x+r.w-5,yy),3)
    if g.vision.active:
        lay=pg.Surface((w,h),pg.SRCALPHA);lay.fill((13,53,75,78));win.blit(lay,(0,0))
        missing=[cl['at'] for i,cl in enumerate(d['clues']) if i not in g.found]
        if g.level:goal=chapter2.target(g)
        else:goal=missing[0] if missing else d['echo'] if not g.echo_got else d['console']
        px,py=at(g.player.pos);dx,dy=goal[0]-g.player.pos.x,goal[1]-g.player.pos.y;ang=math.atan2(dy,dx)
        for i in range(1,6):
            distance=26+i*23;xx=px+math.cos(ang)*distance;yy=py+math.sin(ang)*distance
            pg.draw.ellipse(win,(97,218,237),(xx-5,yy-9,10,18),2)
        pg.draw.circle(win,teal,(px,py),82,2)
        res.text(win,'WHISPER VISION',(w//2,152),16,teal,bold=True,anchor='center',shadow=True)
        if not g.echo_got:mark(d['echo'],'ECHO',teal,26)
        for i,cl in enumerate(d['clues']):
            if i not in g.found and cl.get('hidden'):mark(cl['at'],'?',teal,24)

def _background(pg,win,t):
    w,h=win.get_size()
    for y in range(h):pg.draw.line(win,tuple(int(a+(b-a)*y/h) for a,b in zip((9,14,30),(43,29,57))),(0,y),(w,y))
    for i in range(5):
        x=35+i*225;arch=pg.Rect(x,50,180,420)
        pg.draw.rect(win,(37,42,58),arch,border_radius=80)
        pg.draw.arc(win,(162,131,86),arch,0,math.pi*2,3)
        for dx in (45,90,135):pg.draw.line(win,(88,83,82),(x+dx,110),(x+dx,450),2)
        for y in (190,280,370):pg.draw.line(win,(88,83,82),(x+10,y),(x+170,y),2)
    for y in range(480,h,35):pg.draw.line(win,(115,91,75),(0,y),(w,y),1)
    for x in range(-300,w+300,130):pg.draw.line(win,(112,90,76),(w//2,460),(x,h),1)
    layer=pg.Surface((w,h),pg.SRCALPHA)
    for i in range(65):
        x=(i*131+int(t*(7+i%4)))%w;y=(i*73-int(t*(6+i%3)))%h
        pg.draw.circle(layer,(235,196,120,120),(x,y),1+i%2)
    win.blit(layer,(0,0))

def _hero(pg,win,res,agent,center,size,t,celebrate=False):
    art=res.sprites[agent['id']][0];img=pg.transform.smoothscale(art,size)
    x,y=center;lift=abs(math.sin(t*2.6))*14 if celebrate else math.sin(t*1.8)*3
    if celebrate:img=pg.transform.rotate(img,math.sin(t*2.6)*4)
    pg.draw.ellipse(win,(16,18,28),(x-size[0]//3,y+size[1]//2-10,size[0]*2//3,18))
    win.blit(img,img.get_rect(center=(x,y-int(lift))))
    if celebrate:
        for j in range(5):
            a=t*1.3+j*math.tau/5;xx=x+math.cos(a)*size[0]*.45;yy=y-30+math.sin(a)*size[1]*.33
            pg.draw.polygon(win,(249,218,145),[(xx,yy-6),(xx+3,yy),(xx,yy+6),(xx-3,yy)])

def scene(g,pg,win,res,panel,agents,gold,white,muted):
    t=max(0,g.time-g.scene_at);a=agents[g.hero]
    win.blit(res.art('exterior_clean.jpg' if g.state=='intro' else 'sanctum_clean.jpg' if g.state=='awakening' else 'dawn_clean.jpg'),(0,0))
    if g.state=='intro':
        _hero(pg,win,res,a,(800,378),(172,194),0)
        for i in range(3):
            art=res.art(f'fragment_{i}.png',(92,135));a0=t*.55+i*math.tau/3
            win.blit(art,art.get_rect(center=(295+95*math.cos(a0),280+86*math.sin(a0))))
        title='THE NIGHT THE HEART SHATTERED'
        words=['CURATOR: The Heart of Eternity protected this museum for centuries.','At midnight it shattered. The guards turned, and the doors locked.','OPERATOR: Recover its three fragments. Bring them home to the pedestal.']
        sub='CHAPTER ZERO  /  THE DISTRESS SIGNAL'
    elif g.state=='awakening':
        _hero(pg,win,res,a,(235,345),(185,208),0)
        img=pg.transform.smoothscale(res.sprites['keeper'][0],(300,338));win.blit(img,img.get_rect(midbottom=(780,449)))
        title='THE KEEPER AWAKENS';sub='FINAL ENCOUNTER  /  THE SANCTUM IS SEALED'
        words=['KEEPER: The Heart belongs to the museum. You shall not take it.','The northern chamber seals behind you. The curse gathers its strength.','HEROINE: I am not here to steal it. I am here to put it right.']
    else:
        _hero(pg,win,res,a,(245,345),(220,248),0)
        art=res.art('heart.png',(255,330));win.blit(art,art.get_rect(center=(690,300)))
        if t<2.2:
            for i in range(3):
                fragment=res.art(f'fragment_{i}.png',(64,90));ang=i*math.tau/3+t*2
                rad=max(0,110*(1-t/2.2));win.blit(fragment,fragment.get_rect(center=(690+rad*math.cos(ang),240+rad*math.sin(ang))))
        title='THE HEART OF ETERNITY';sub='AT DAWN  /  THE MUSEUM IS SAFE'
        words=['The three fragments reunite on the sacred pedestal.','The curator’s whisper fades: Thank you. We can finally rest.','You escaped the sanctuary. The museum is free.']
    res.text(win,sub,(560,35),17,gold,bold=True,anchor='center',shadow=True)
    res.text(win,title,(560,78),37,white,True,True,anchor='center',shadow=True)
    panel(win,pg.Rect(90,485,940,180),(16,23,39),gold,alpha=248)
    for i,line in enumerate(words):res.text(win,line,(560,520+i*36),21,white,anchor='center')
    g.ui((807,620,196,35),'CONTINUE','scene_continue',True)

def victory(g,pg,win,res,panel,agents,gold,white,muted):
    a=agents[g.hero];win.blit(res.art('dawn_clean.jpg'),(0,0))
    res.text(win,'MISSION COMPLETE',(560,37),16,gold,bold=True,anchor='center',shadow=True)
    res.text(win,'THE MUSEUM IS FREE',(560,82),45,white,True,True,anchor='center',shadow=True)
    panel(win,pg.Rect(35,130,425,423),(18,25,39),gold,alpha=240)
    _hero(pg,win,res,a,(245,318),(265,298),0)
    res.text(win,a['name']+'  /  VICTORIOUS',(247,156),25,gold,True,True,anchor='center')
    line=('The museum deserves its dawn.','We made it out. That is enough.','It is over. They are safe again.')[g.hero]
    res.text(win,line,(247,493),17,white,anchor='center')
    panel(win,pg.Rect(478,130,607,423),(18,25,39),gold,alpha=242)
    res.text(win,'THE HEART RESTORED',(781,161),26,gold,True,True,anchor='center')
    art=res.art('heart.png',(126,150));win.blit(art,art.get_rect(center=(781,252)))
    stats=[('FRAGMENTS',f'{g.artifacts}/3'),('SCORE',str(g.score)),('ENEMIES',str(g.kills)),('TIME',f'{int(g.ttime)//60:02d}:{int(g.ttime)%60:02d}')]
    for i,(label,value) in enumerate(stats):
        x=550+i*153;res.text(win,label,(x,354),14,muted,bold=True,anchor='center');res.text(win,value,(x,386),27,gold,True,True,anchor='center')
    pg.draw.line(win,gold,(505,413),(1058,413),1)
    res.text(win,'ACHIEVEMENTS',(781,435),16,gold,bold=True,anchor='center')
    names=sorted(g.achv)
    for i,name in enumerate(names[:6]):
        x=615+(i%2)*330;y=466+(i//2)*25
        res.text(win,'+ '+name,(x,y),15,white,anchor='center')
    res.text(win,f'Memories found: {g.echoes}   |   Security alarms: {g.alarms}',(560,587),17,white,anchor='center',shadow=True)
    g.ui((292,619,250,52),'MAIN MENU','menu');g.ui((565,619,265,52),'NEW ADVENTURE','new',True)

def fall_overlay(g,pg,win):
    f=min(1,max(0,(g.time-g.player.death_at)/1.15))
    gray=pg.transform.grayscale(win);gray.set_alpha(int(190*f));win.blit(gray,(0,0))
    layer=pg.Surface(win.get_size(),pg.SRCALPHA);layer.fill((15,6,20,int(170*f)));win.blit(layer,(0,0))

def defeat(g,pg,win,res,panel,agents,gold,white,muted):
    t=max(0,g.time-g.player.death_at-1.15);a=agents[g.hero]
    _background(pg,win,t)
    veil=pg.Surface(win.get_size(),pg.SRCALPHA);veil.fill((40,8,24,126));win.blit(veil,(0,0))
    rose=(215,148,157)
    res.text(win,'MISSION INTERRUPTED',(560,36),16,rose,bold=True,anchor='center')
    res.text(win,'THE DARKNESS PREVAILS',(560,83),42,rose,True,True,anchor='center',shadow=True)
    panel(win,pg.Rect(36,135,446,454),(26,19,35),rose,alpha=247)
    res.text(win,a['name']+'  /  FALLEN',(259,165),25,rose,True,True,anchor='center')
    art=pg.transform.smoothscale(res.sprites[a['id']][0],(252,284))
    art=pg.transform.rotate(art,-72);art.set_alpha(205)
    pg.draw.ellipse(win,(10,9,19),(83,360,352,47));win.blit(art,art.get_rect(center=(259,317)))
    for i,pts in enumerate([[(237,432),(256,404),(269,430),(251,443)],[(272,434),(286,419),(301,447),(278,456)],[(222,448),(233,438),(247,454),(234,467)]]):
        pg.draw.polygon(win,((154,107,128),(106,102,153),(123,147,157))[i],pts);pg.draw.lines(win,rose,True,pts,1)
    line=('Not yet. I cannot leave them here.','One more breath. One more chance.','The Heart still needs a guardian.')[g.hero]
    res.text(win,line,(259,509),17,white,anchor='center')
    res.text(win,'The escape route collapsed.' if g.escape_t==0 else 'The Heart awaits your return.' if not g.restored else 'The exit is still within reach.',(259,544),16,muted,anchor='center')
    panel(win,pg.Rect(503,135,581,454),(20,25,39),rose,alpha=248)
    res.text(win,'YOUR JOURNEY IS NOT OVER',(794,165),24,white,True,True,anchor='center')
    res.text(win,f'Gallery {g.level+1}  |  Fragments {g.artifacts}/3  |  Score {g.score}',(794,205),17,muted,anchor='center')
    res.text(win,f'Revival tokens remaining: {g.lives}',(794,237),18,rose,anchor='center')
    g.ui((544,269,500,53),f'REVIVE  ({g.lives} LEFT)','revive',True,active=g.lives>0)
    g.ui((544,335,500,53),'RETRY THIS GALLERY','restart_level')
    g.ui((544,401,500,53),'RESTART ADVENTURE','restart_all')
    g.ui((544,467,500,53),'RETURN TO MAIN MENU','menu')
    res.text(win,'Revive preserves progress; retry restarts the gallery.',(794,548),15,muted,anchor='center')
    res.text(win,'The whispers have not fallen silent forever.',(560,643),20,rose,True,anchor='center')

def revival(g,pg,win,res,panel,agents,gold,white,muted):
    t=max(0,g.time-g.scene_at);a=agents[g.hero]
    _background(pg,win,t)
    teal=(125,225,219)
    res.text(win,'A SECOND CHANCE',(560,68),42,white,True,True,anchor='center',shadow=True)
    for i in range(5):
        r=50+int((t*85+i*29)%180);layer=pg.Surface((400,400),pg.SRCALPHA)
        pg.draw.circle(layer,(*teal,max(8,110-r//2)),(200,200),r,3);win.blit(layer,(360,124))
    _hero(pg,win,res,a,(560,331),(260,293),t,False)
    for i in range(32):
        ang=t*1.5+i*math.tau/32;r=100+25*math.sin(t*3+i)
        x=int(560+math.cos(ang)*r);y=int(420-(t*95+i*17)%235)
        pg.draw.circle(win,teal,(x,y),2+i%2)
    res.text(win,a['name']+' RETURNS',(560,500),23,gold,True,True,anchor='center')
    pg.draw.rect(win,(16,23,40),(390,542,340,14),border_radius=7)
    pg.draw.rect(win,teal,(390,542,max(1,int(340*(g.player.hp/g.player.max_hp)*min(1,t/2))),14),border_radius=7)
    res.text(win,'Your mission continues. The Heart is waiting.',(560,591),20,white,anchor='center')
