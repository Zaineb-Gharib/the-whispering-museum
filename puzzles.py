SYMBOLS=['SUN','MOON','STAR','EYE','CROWN','KEY']
GOAL=list(range(1,9))+[0]

def near(i):return [j for j in range(9) if abs(i//3-j//3)+abs(i%3-j%3)==1]

def make(kind,rng):
    if kind=='tiles':
        b=GOAL[:];h=[];last=None
        for _ in range(20):z=b.index(0);j=rng.choice([j for j in near(z) if j!=last]);b[z],b[j]=b[j],b[z];h.append(z);last=z
        if b==GOAL:z=b.index(0);j=near(z)[0];b[z],b[j]=b[j],b[z];h.append(z)
        return dict(kind=kind,title='THE SHATTERED MOSAIC',hint='Slide neighboring tiles into the empty space. Rebuild 1–8 in order.',initial=b,solution=h[::-1])
    return dict(kind='symbols',title='THE ARCHIVE SEAL',hint='Read the inscriptions and align the three symbols.',initial=[0,0,0],solution=rng.sample(range(6),3))

def apply(p,v,i,d=1):
    if p['kind']=='tiles':
        z=v.index(0)
        if i in near(z):v[z],v[i]=v[i],v[z]
    else:v[i]=(v[i]+d)%6

def solved(p,v):return v==(GOAL if p['kind']=='tiles' else p['solution'])

def draw(g,pg,win,res,panel,GOLD,TEAL,WHITE,MUTED,PINK):
    p=g.museum.data['mechanism'];v=g.pvals
    g.draw_dim(220);panel(win,pg.Rect(70,90,980,565),(17,26,42),GOLD,alpha=255)
    res.text(win,p['title'],(560,125),34,GOLD,True,True,anchor='center')
    res.text(win,p['hint'],(560,169),18,WHITE,anchor='center')
    def cell(x,y,w,h,i,t):
        r=pg.Rect(x,y,w,h);panel(win,r,(30,42,58),TEAL if i==g.slot else GOLD,alpha=255)
        res.text(win,t,r.center,26,WHITE,anchor='center');g.buttons.append((r,f'puz:{i}:1',True))
    if p['kind']=='tiles':
        for i,a in enumerate(v):
            x=397+i%3*108;y=208+i//3*108
            if a:cell(x,y,98,98,i,str(a))
            else:pg.draw.rect(win,(8,15,25),(x,y,98,98),border_radius=9)
        tip='Click a tile adjacent to the empty space.';ty=548
    else:
        for i,a in enumerate(v):x=260+i*220;cell(x,290,200,130,i,SYMBOLS[a]);g.ui((x,435,90,42),'-',f'puz:{i}:-1');g.ui((x+110,435,90,42),'+',f'puz:{i}:1')
        tip='Read the two curator notes in your journal.';ty=538
    res.text(win,tip,(560,ty),17,MUTED,anchor='center')
    if g.perr:res.text(win,g.perr,(560,570),17,PINK,anchor='center')
    g.ui((300,596,230,42),'CANCEL','close_puzzle');g.ui((590,596,230,42),'ACTIVATE','confirm_puzzle',True)
