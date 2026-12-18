import math
from levels import STATIONS

BRIDGES=((1265,1380,225,46),(665,900,225,46),(1900,900,225,46),(1145,420,225,46))
STAGE=(1,2,2,3)
PENDULUMS=((1240,695),(1990,1180),(1990,245))
NAMES=('I  /  DRIVE','II  /  TRANSFER','III  /  RELEASE')

def gates(t,stage):return [r for i,r in enumerate(BRIDGES) if not (stage>=STAGE[i] and (t+i*1.7)%6.0<4.1)]

def escape_time(diff):return {'explorer':40,'adventurer':30,'nightmare':23}[diff]

def objective(g):
    if g.stage<3:return f'Power station {g.stage+1}/3 [E]'
    if not g.got_art:return 'Recover the second fragment'
    return f'ESCAPE THE OVERLOAD — {math.ceil(g.escape_t or 0)}s'

def target(g):
    if g.stage<3:return STATIONS[g.stage]
    return g.museum.data['artifact'] if not g.got_art else g.museum.data['exit']

def draw(pg,win,res,g):
    t=g.ltime;stage=g.stage;at=g.scr
    gold=(220,176,98);cyan=(108,224,218)
    for i,(x,y,w,h) in enumerate(BRIDGES):
        sx,sy=at((x,y));opened=stage>=STAGE[i] and not any((r.x,r.y,r.w,r.h)==(x,y,w,h) for r in g.museum.gates)
        if opened:
            pg.draw.rect(win,(86,90,80),(sx,sy,w,h));pg.draw.rect(win,cyan,(sx,sy,w,h),2)
            for xx in range(sx+5,sx+w,15):pg.draw.line(win,(155,144,107),(xx,sy+3),(xx,sy+h-3),2)
        label='BRIDGE EXTENDED' if opened else 'POWER REQUIRED' if stage<STAGE[i] else 'RETRACTED'
        res.text(win,label,(sx+w//2,sy-24),14,cyan if opened else gold,bold=True,anchor='center',shadow=True)
    for i,(x,y) in enumerate(STATIONS):
        sx,sy=at((x,y));col=cyan if i<stage else (135,103,68)
        for side in (-1,1):
            pg.draw.line(win,(28,31,35),(sx+side*39,sy),(sx+side*118,sy),12)
            pg.draw.line(win,col,(sx+side*39,sy),(sx+side*118,sy),3)
            for j in range(4):pg.draw.circle(win,col,(sx+side*(43+int((j*20+t*52)%74)),sy),3)
    for q in ((580,650),(1630,1180),(2020,1510),(950,260)):
        x,y=at(q)
        for j in range(5):f=(t*.6+j*.2)%1;pg.draw.circle(win,(int(93-36*f),int(128-36*f),int(135-36*f)),(int(x+math.sin(t+j)*13*f),int(y-45*f)),int(4+8*f),1)
    if g.escape_t is not None:
        veil=pg.Surface(win.get_size(),pg.SRCALPHA);veil.fill((118,24,18,int(25+15*math.sin(t*8))));win.blit(veil,(0,0))
        for i in range(20):x=int((i*127+t*30)%win.get_width());y=int(76+(i*73+t*90)%(win.get_height()-76));pg.draw.line(win,(245,145,84),(x,y),(x-5,y-9),2)
    for i,q in enumerate(STATIONS):
        x,y=at(q);active=i<stage;current=i==stage;col=cyan if active or current else (100,103,120)
        art=res.art('generator.png',(92,119));win.blit(art,art.get_rect(midbottom=(x,y+32)))
        if active or current:pg.draw.ellipse(win,col,(x-35,y+20,70,18),2)
        res.text(win,NAMES[i],(x,y+52),16,col,bold=True,anchor='center',shadow=True)
        res.text(win,'ONLINE' if active else 'E TO ACTIVATE' if current else 'SEALED',(x,y+72),13,col,anchor='center',shadow=True)

def hud(pg,win,res,g):
    if g.escape_t is not None:
        s=max(0,math.ceil(g.escape_t));col=(246,94,107) if s<=10 else (240,190,105)
        pg.draw.rect(win,(30,17,29),(410,168,300,48),border_radius=6);pg.draw.rect(win,col,(410,168,300,48),2,border_radius=6)
        res.text(win,f'ESCAPE  /  00:{s:02d}',(560,192),23,col,bold=True,anchor='center')
    else:
        for i in range(3):
            col=(105,219,211) if i<g.stage else (205,171,103) if i==g.stage else (77,80,95)
            pg.draw.rect(win,(18,27,41),(472+i*60,145,53,9),border_radius=3);pg.draw.rect(win,col,(472+i*60,145,53,9),2 if i>=g.stage else 0,border_radius=3)
