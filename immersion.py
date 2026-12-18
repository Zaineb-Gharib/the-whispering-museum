ROOM_LINES=(
 ('The guards are still wearing their uniforms. What happened to them?', 'A trail of dust ends at an empty display case.', 'Someone left in a hurry. The curator must have known.'),
 ('The clocks disagree, but something is still moving.', 'Listen to the machinery. Wait for the gate to open.', 'The second fragment is feeding these mechanisms.'),
 ('The air is colder here. The fragments are calling to each other.', 'These guardians were placed here to protect something.', 'The northern chamber is too quiet. Stay alert.'))
ECHO_LINES=("Curator's memory: I hid the first fragment before the guards turned.","Curator's memory: The clocks stopped at midnight. The Heart was breaking.","Curator's memory: The Keeper was our protector. Return the Heart to end this.")
HERO_LINES=(
 ('I will find out what happened here.','One fragment closer to the truth.','The museum deserves its dawn.'),
 ('Quietly now. No one needs to see me.','Keep moving. I can still make it.','We made it out. That is enough.'),
 ('I will not leave this place to the curse.','I can carry the weight of this mission.','It is over. They are safe again.'))

class Atmosphere:
    def __init__(self):
        self.visited=set();self.line='';self.speaker='';self.until=0;self.cooldown=0;self.event_at=-100;self.event_pos=None;self.cue=None
    def say(self,speaker,line,t,seconds=4.2):
        self.speaker=speaker;self.line=line;self.until=t+seconds
    def enter(self,rooms,pos,level,hero,t):
        if t<self.cooldown or t<self.until:return None
        for i,(x,y,w,h,name) in enumerate(rooms):
            if x+18<=pos[0]<=x+w-18 and y+18<=pos[1]<=y+h-18 and i not in self.visited:
                self.visited.add(i);self.cooldown=t+8
                line=ROOM_LINES[level][i%3]
                self.say(hero,line,t);self.event_at=t;self.event_pos=tuple(pos);self.cue=name
                return ('room',i)
        return None

def music_candidate(root, name):
    for ext in ('.mp3','.ogg','.wav'):
        p=root/(name+ext)
        if p.is_file() and p.stat().st_size>1000:return p
    return None

def lighting(pg,win,g,hud):
    w,h=win.get_size();t=g.ltime
    col=((220,188,133),(154,190,188),(174,132,207))[g.level]
    for i in range(24):
        xx=(i*149+int(t*(5+i%3))-int(g.camera.x))%w
        yy=hud+(i*97-int(t*(3+i%4))-int(g.camera.y))%(h-hud)
        pg.draw.circle(win,col,(xx,yy),1 if i%6 else 2)

def dialogue(pg,win,res,panel,g,gold,white,hud):
    a=g.mood;t=g.ltime
    if a.event_pos and 0<=t-a.event_at<1.6:
        x,y=g.scr(a.event_pos);r=int(25+75*(t-a.event_at))
        pg.draw.circle(win,(111,139,149),(x,y),r,1)
    if not a.line or t>=a.until:return
    r=pg.Rect(24,win.get_height()-117,700,68)
    panel(win,r,(13,20,31),gold,8,224)
    res.text(win,a.speaker.upper(),(r.x+15,r.y+9),13,gold,bold=True)
    size=17
    while size>12 and res.font(size).size(a.line)[0]>r.w-32:size-=1
    res.text(win,a.line,(r.x+15,r.y+32),size,white)
