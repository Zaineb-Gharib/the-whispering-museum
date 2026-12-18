import random
from puzzles import make,SYMBOLS
WORLD_W,WORLD_H=2640,1800
LAYOUTS=[
 [('wall',860,65,42,530),('wall',860,810,42,460),('wall',860,1490,42,245),('wall',1740,65,42,410),('wall',1740,690,42,600),('wall',1740,1510,42,225),('wall',65,590,550,42),('wall',1080,590,390,42),('wall',1960,590,615,42),('wall',65,1260,550,42),('wall',1080,1260,390,42),('wall',1960,1260,615,42)],
 [('wall',65,420,1080,46),('wall',1370,420,1205,46),('wall',65,900,600,46),('wall',890,900,1010,46),('wall',2125,900,450,46),('wall',65,1380,1200,46),('wall',1490,1380,1085,46),('wall',1100,465,45,180),('wall',1500,1080,45,300)]]
PROPS=[
 [('case',220,240,220,95),('case',490,310,180,90),('cabinet',1140,220,120,190),('bench',1350,350,190,60),('case',2030,250,220,100),('column',380,820,80,105),('case',230,1050,220,90),('bench',1190,970,220,65),('column',1540,815,85,105),('case',2180,985,190,100),('cabinet',380,1450,110,190),('bench',1240,1550,200,60),('case',2200,1510,210,95)],
 [('clock',340,180,110,130),('clock',820,180,110,130),('gear',1700,145,170,170),('gear',2180,200,190,190),('gear',350,620,180,180),('gear',1370,620,160,160),('clock',2300,680,105,130),('gear',400,1100,190,190),('clock',1120,1100,100,130),('gear',1830,1120,190,190),('clock',600,1530,110,130),('gear',2100,1510,170,170)]]
ROOMS=[
 [(110,110,700,420,'PORTRAIT WING'),(950,110,730,420,'CURATOR ARCHIVE'),(1800,110,720,420,'SCULPTURE WING'),(110,660,700,540,'SECURITY WING'),(950,660,730,540,'GRAND EXHIBITION'),(1800,660,720,540,'RARE COLLECTION'),(110,1330,700,350,'STORAGE'),(950,1330,730,350,'ENTRANCE LOBBY'),(1800,1330,720,350,'CONSERVATION')],
 [(110,110,2410,265,'ASTRONOMICAL GALLERY'),(110,500,2410,350,'PENDULUM HALL'),(110,980,2410,340,'CLOCKWORK WORKSHOP'),(110,1460,2410,220,'SOUTH ACCESS')]]
POINTS=[(180,180),(720,180),(1040,480),(1580,480),(1880,180),(2470,480),(200,700),(720,1120),(1040,750),(1600,1120),(1880,750),(2470,1120),(180,1650),(720,1650),(1040,1450),(1600,1650),(1880,1450),(2470,1650)]
STATIONS=((1600,1610),(1320,1200),(850,740))
LEVELS=[
 {'name':'The Gallery of Secrets','subtitle':'I  /  THE SILENT GALLERY','story':['The Heart of Eternity has shattered, corrupting the museum guards.','Find the curator notes. Use V to reveal the hidden spectral inscription.','Avoid sweeping security cameras and recover the first fragment.']},
 {'name':'The Hall of Time','subtitle':'II  /  THE CLOCKWORK GALLERY','story':['Restore three power stations in order to cross the mechanical wing.','Time the retracting bridges and avoid swinging pendulums.','Recover the fragment, then escape before the machinery overloads.']},
 {'name':'The Forbidden Collection','subtitle':"III  /  THE KEEPER'S SANCTUM",'story':['Jump across the sealed galleries and collect three relic keys.','Defeat the guardians, activate three seals and confront the Keeper.','Destroy his ward crystals, restore the Heart, and jump to the exit.']}]
AGENTS=[
 {'id':'elara','name':'ELARA','role':'THE OPERATIVE','descriptor':'Balanced fighter / precise combat','health':120,'speed':236,'damage':27,'ammo':16,'special':'TRIPLE PULSE','special_desc':'Q: three focused bolts (costs 3 ammo)','color':(238,166,107)},
 {'id':'vera','name':'VERA','role':'THE INFILTRATOR','descriptor':'Fast scout / agile escape','health':95,'speed':304,'damage':21,'ammo':20,'special':'SHADOW DASH','special_desc':'Q: phase forward and avoid damage','color':(103,208,230)},
 {'id':'raven','name':'RAVEN','role':'THE SENTINEL','descriptor':'Tough defender / stronger melee','health':155,'speed':209,'damage':37,'ammo':12,'special':'AEGIS WARD','special_desc':'Q: temporary shield that absorbs hits','color':(184,142,241)}]

def build(i,seed):
    d={'objects':LAYOUTS[i]+PROPS[i],'rooms':ROOMS[i]}
    if i:
        d.update(clues=[],enemies=[],nodes=STATIONS,start=(1000,1610),artifact=(1200,260),exit=(2460,1610),echo=(180,1030))
        return d
    rng=random.Random(seed);pts=POINTS[:];start=pts.pop(14);rng.shuffle(pts);used=[start]
    def clear(q):
        x,y=q
        return 105<x<WORLD_W-105 and 105<y<WORLD_H-105 and not any(x+35>ox and x-35<ox+w and y+35>oy and y-35<oy+h for _,ox,oy,w,h in d['objects'])
    def take(gap):
        for i,p in enumerate(pts):
            if clear(p) and all((p[0]-q[0])**2+(p[1]-q[1])**2>gap**2 for q in used):used.append(p);return pts.pop(i)
        p=pts.pop();used.append(p);return p
    d.update(start=start,exit=take(260),console=take(245),artifact=take(245))
    d['clues']=[{'at':take(245)},{'at':take(245)}]
    kind=rng.choice(('tiles','symbols'));p=d['mechanism']=make(kind,rng);s=p['solution']
    if kind=='tiles':hints=['The mosaic was shattered. Slide tiles into the empty space.','Restore the numbered pieces from 1 to 8, blank last.']
    else:hints=['The first two symbols are '+' - '.join(SYMBOLS[i] for i in s[:2])+'.','The last symbol is '+SYMBOLS[s[-1]]+'.']
    for c,t,h in zip(d['clues'],('CURATOR NOTE','MECHANISM INSCRIPTION'),hints):c.update(title=t,text=h)
    d['enemies']=[]
    for _ in range(5):
        pos=take(215)
        ends=[(pos[0]+dx,pos[1]+dy) for dx,dy in ((110,0),(-110,0),(0,110),(0,-110)) if all(clear((pos[0]+dx*t/10,pos[1]+dy*t/10)) for t in range(11))]
        d['enemies'].append({'kind':'guard','at':pos,'way':[pos,rng.choice(ends)] if ends else [pos]})
    d['echo']=take(150);d['clues'][1]['hidden']=True
    return d
