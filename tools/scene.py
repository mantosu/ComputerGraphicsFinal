"""Generate the common triangulated OBJ, in metres, with +Y up."""
from math import pi, cos, sin, atan2
import random
from pathlib import Path
random.seed(74)
R=random.uniform
base=Path(__file__).resolve().parents[1]/'assets'
M=dict(stone=(.34,.41,.52),dark=(.09,.14,.24),chalk=(.61,.64,.7),
       basalt=(.18,.22,.34),gold=(.95,.54,.17),water=(.03,.18,.24),
       glyph=(1,.58,.15),crystal=(.12,.9,1),petal=(.38,.24,1),reed=(.08,.48,.44))
for i in range(3): M['fire'+str(i)]=(1,.26,.045)
with open(base/'garden.mtl','w') as f:
    for name,c in M.items():
        e={'glyph':3,'crystal':2,'petal':2.3}.get(name,22 if name.startswith('fire') else 0)
        print('newmtl',name,'\nKd',*c,'\nKe',*(round(k*e,4) for k in c),'\nPr',.09 if name=='water' else .32 if name=='gold' else .8,file=f)
out=open(base/'garden.obj','w')
print('mtllib garden.mtl',file=out)
nv=nf=0
def mesh(m,pts,faces):
    global nv,nf
    print('usemtl',m,file=out)
    for p in pts: print('v %.5f %.5f %.5f'%p,file=out)
    for face in faces:
        for j in range(1,len(face)-1):
            print('f',nv+1+face[0],nv+1+face[j],nv+1+face[j+1],file=out)
            nf+=1
    nv+=len(pts)
def strip(m,a,b,cap=True):
    n=len(a)
    faces=[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    if cap:faces.extend([tuple(range(n)),tuple(reversed(range(n,2*n)))])
    mesh(m,a+b,faces)
def pillar(m,x,y,z,r,h,t=1,n=8,rot=0,dx=0,dz=0):
    def ring(k):
        return [(x+k*dx+r*(t if k else 1)*cos(2*pi*i/n+rot),y+k*h,z+k*dz+r*(t if k else 1)*sin(2*pi*i/n+rot)) for i in range(n)]
    strip(m,ring(0),ring(1))
def block(m,x,y,z,w,h,d,ang=0):
    def corners(Y):
        return [(x+a*w*cos(ang)-b*d*sin(ang),Y,z+a*w*sin(ang)+b*d*cos(ang)) for a,b in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    strip(m,corners(y),corners(y+h))
def arc(m,x,y,z,r,w,d,a,b,n):
    for i in range(n):
        def points(Z):
            return [(x+u*cos(v),y+u*sin(v),Z) for u,v in [(r,a),(r,b),(r+w,b),(r+w,a)]]
        a0,b0=a,b
        a,b=a0+(b0-a0)*i/n,a0+(b0-a0)*(i+1)/n
        strip(m,points(z-d/2),points(z+d/2))
        a,b=a0,b0
block('water',0,-.15,0,170,.15,165)
# Terraced cavern walls and distant cliffs
for i in range(230):
    x=R(-65,65)
    z=R(-59,-36) if abs(x)<17 else R(-55,26)
    h=R(3,17)+abs(x)*.46 if abs(x)>5 else 4+R(0,2)
    pillar('basalt',x,-2,z,R(2,6),h,R(.14,.94),6,R(0,3),R(-3,3))
    if abs(x)>26: pillar('dark',x,37,z,R(3,8),-R(5,19),.05,6)
for side in [-1,1]:
    for i in range(100):
        x=side*R(6.3,16)
        z=R(-26,21)
        pillar(random.choice(['basalt','dark','stone']),x,-1,z,R(.45,2.5),R(.6,1.4)+(abs(x)-6)*R(.02,1.35),R(.35,1.1),6,R(0,3),R(-.6,.6))
# Ruined aqueducts and bridges
for z,y,offset in [(-31,10,-2),(-20,4,1)]:
    for i in range(-5,6):
        x=offset+i*7
        if abs(x)<5:continue
        pillar('stone',x,-1,z,1.45,y+1,.83,8)
        for k in [0,.42]:block('chalk',x,y-k,z,2.55,.26,2.5)
        if abs(x+7)<5 or i==5:continue
        arc('stone',x+3.5,y,z,2.6,1,1.8,0,pi,15)
        block('dark',x+3.5,y+3.36,z,7,.48,2.4)
        block('chalk',x+3.5,y+3.85,z,7,.18,2.65)
        for j in range(4):pillar('gold',x+j*1.75,y+4,z,.13,R(.35,1.4),.8,5)
# Central tidal dial and steps
for i in range(5): pillar('stone' if i%2==0 else 'dark',0,i*.24-.1,-10,5-i*.4,.26,1,32)
for r,w,m in [(4.4,.35,'gold'),(4.28,.055,'glyph'),(4.92,.055,'glyph'),(3.96,.035,'glyph')]:
    arc(m,0,5.6,-10,r,w,.18,0,2*pi,80)
for i in range(48):
    a=i*pi/24
    arc('glyph' if i%4==0 else 'gold',0,5.6,-10,4.74,.69 if i%4==0 else .28,.28,a-.014,a+.014,1)
for side in (-1,1):
    for j in range(7):
        x=side*(5.4+.38*sin(j*1.4))
        z=14-j*5
        h=[9,4,7.9,2.8,10,12,6][j]+(1 if side>0 else 0)
        pillar('dark',x,-1,z,1.46,1.68,.91)
        for Y,r,H,m in [(0.68,1.2,.23,'chalk'),(.91,1,.35,'gold'),(1.26,.84,h,'stone'),(h+1.26,1,.26,'gold'),(h+1.52,1.25,.3,'chalk')]:
            pillar(m,x,Y,z,r,H,.94,10)
        for k in range(8):
            a=k*pi/4
            pillar('dark',x+.8*cos(a),1.25,z+.8*sin(a),.08,h,.95,5)
        for Y in [1.4,h+1.05]:pillar('glyph',x,Y,z,.89,.045,1,12)
        if h>7: pillar('dark',x,h+1.82,z,.79,2.5,.03)
    for j in range(9):
        h=R(1,5)+j*.68
        pillar('dark',side*(6+j*.63),0,-12,1,h,.62)
        pillar('crystal',side*(6+j*.63),h,-12,.38,R(.4,2),.03)
# Broken walkway with brass inlays
for i in range(26):
    z=18-i*.96
    x=.38*sin(z*.6)
    for k in [-1,0,1]:
        if k and random.random()<.21: continue
        block(random.choice(['chalk','stone','stone']),x+k*.93,R(-.25,-.19),z,.9,.5,.92,R(-.06,.06))
    if i%2==0:block('gold',x,.315,z,.35,.018,.35,pi/4)
    for k in [-1,1]:
        if i%4==0: pillar('crystal',k*1.6,.08,z,.09,.32,.05,5)
for i,(x,z) in enumerate([(-2.5,10),(2.5,4),(-2.5,-2)]):
    for y,r,h,t,m in [(-.25,1.42,.62,.95,'stone'),(.37,1,.21,.87,'gold'),(.58,.72,.86,.6,'dark'),(1.44,.44,.38,1.8,'gold'),(1.82,.84,.08,.97,'glyph')]:
        pillar(m,x,y,z,r,h,t,10)
    for k in range(6):
        a=k*pi/3
        pillar('gold',x+.65*cos(a),1.85,z+.65*sin(a),.11,.49,.03,5)
    pillar('fire'+str(i),x,1.91,z,.38,.46,1,6)
    pillar('fire'+str(i),x,2.37,z,.38,.76,.02,6)
for i in range(140):
    x=random.choice([-1,1])*R(3.4,8)
    z=R(-12,18)
    y=R(.01,.65)
    pillar('basalt',x,-.65,z,R(.32,1.4),y+.65,.74,6,R(0,3))
    for j in range(10):
        X=x+R(-.4,.4)
        Z=z+R(-.4,.4)
        h=R(.14,.69)
        d=R(-.28,.28)
        mesh('reed',[(X-.06,y,Z),(X+.06,y,Z),(X+d,y+h,Z+.12)],[(0,1,2)])
        if j%3==0: pillar(random.choice(['crystal','petal']),X+d,y+h*.8,Z+.12,.062,h*.6,.025,4,0,d*.38)
out.close()
print(nv,'vertices',nf,'triangles')

