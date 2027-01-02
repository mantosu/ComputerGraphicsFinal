"""The two gates of mist: a blue one in a doorway across the cleft, a golden one in a curtain of flowstone in the cave. Used by build_slice.py and
build_ancestor_road.py inside Unreal Editor 5.6; needs gate_mesh.py, which makes what the mist stands in.

The mist is a sheet that is marched through, not a picture on a plane: it swells and thins, threads run up in it, and it burns brightest along the stone.
The blue one frays and goes out when Blue in MPC_Ancestor falls from 1 to 0 (SiofraJourney.cpp, once somebody has passed it).
"""
import unreal as ue

import build_ancestor as k

b, V, actors = k.b, k.V, k.actors
BLUE_BOX = (420., 640., 730.)    # depth, width, height
GOLD_BOX = (420., 720., 800.)
FROM = -30.                      # their lower side
SKY_BLUE = (.24, .62, 1.)

SHEET = """
float z=q.z+box.z%+f;
%s
float3 p=float3(q.y/118.,z/185.-T*.075,q.x/150.+T*.03);
float w=f.fbm(p*.8+float3(T*.035,0,0));
float n=f.fbm(p+w*2.4);
float run=f.fbm(float3(q.y/30.+w*4.5,z/150.-T*.20,q.x/90.));
float sheet=smoothstep(86.*(.30+.75*n),0.,abs(q.x))*smoothstep(3.,-9.,edge);
float spill=smoothstep(150.,5.,z)*smoothstep(205.,70.,abs(q.x))*smoothstep(75.,-70.,edge)*smoothstep(.36,.66,n);  // what creeps out over the floor
float thread=pow(saturate(1.-abs(run-.5)*8.),3.);
float rim=exp(-abs(edge+9.)/11.);
"""
BLUE = SHEET % (FROM, 'float edge=(z<460.?abs(q.y):length(float2(q.y,z-460.)))-230.;  // below zero inside the doorway (ARCH in gate_mesh.py)') + """
float eaten=(f.fbm(float3(q.y/70.,z/90.,q.x/80.)+T*.05)-.18)*1.55;
float left_=smoothstep(0.,.14,Blue*1.12-eaten)*saturate(Blue*9.), burn=left_*(1.-left_)*4.*step(Blue,.985);
k=max(sheet*(.75+1.1*n),spill*.30)*left_;
c=lerp(float3(.008,.034,.100),float3(.060,.300,.620),smoothstep(.38,.70,n))+float3(.30,.72,1.)*(.42*thread*smoothstep(.30,.60,n)+.95*rim*(.35+.9*run)+1.1*burn);
"""
# The golden one is painted: broad strokes of a brush in four layers, the largest deepest, that follow a slow whirl and rise with it. Each has one colour, the furrows of its
# hairs, and an edge where the paint stands up. Before, it was made of fine rising threads, and looked like fur.
STROKES = """
float way=d.x<0.?-1.:1.; float3 paint=float3(.150,.094,.038);
for(int l=0;l<4;l++){
  float deep=l==0?36.:l==1?12.:l==2?-12.:-34., size=l==0?165.:l==1?112.:l==2?76.:50.;
  float3 s=o+d*max(0.,(way*deep-o.x)/d.x);                     // the layers lie one behind the other and shift as one walks
  float2 at=float2(s.y,s.z+box.z%+f), p=at-float2(9.*sin(T*.10+l*2.),T*(5.+2.5*l)), cell=floor(p/size);
  float near=saturate(1300./(length(s-o)+1.));                 // far off the hairs would only flicker
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){
    float2 id=cell+float2(x,y);
    float3 own=float3(f.h(float3(id,l*7.+1.3)),f.h(float3(id,l*7.+2.6)),f.h(float3(id,l*7.+4.1)));
    float2 mid=(id+.5+(own.xy-.5)*.7)*size, w=(mid+at-p)/300., r=p-mid;
    float turn=(f.n(float3(w*.9,T*.035+l*.3))-.5)*5.2+.9+(own.z-.5)*.7; float2 e=float2(cos(turn),sin(turn));
    float u=dot(r,e)/size, v=dot(r,float2(-e.y,e.x))/size; v+=(own.x-.5)*.8*u*u;
    float hair=lerp(.5,f.n(float3(v*26.,u*1.3,own.y*40.+l*9.)),near);
    float on=smoothstep(1.,.80,abs(v)/.31+.22*(hair-.5))*smoothstep(1.,.62,abs(u)/.80+.45*(hair-.5));
    float tone=saturate(f.fbm(float3(w*1.15,l*.35+T*.03))*1.9-.42+(own.z-.5)*.36);
    float3 ink=lerp(float3(.070,.044,.026),float3(.140,.084,.032),smoothstep(0.,.35,tone));
    ink=lerp(ink,float3(.250,.158,.058),smoothstep(.30,.65,tone)); ink=lerp(ink,float3(.400,.300,.155),smoothstep(.68,1.,tone));
    ink=lerp(ink,float3(.085,.098,.110),.55*step(.86,own.y)*(1.-tone));   // now and then a cool one, or the gold looks flat
    ink*=(.84+.32*hair)*(1.+.30*smoothstep(.14,.28,v)-.20*smoothstep(.14,.28,-v));
    paint=lerp(paint,ink,on*(l==0?1.:.90));
  }
}
""" % FROM
GOLD = """
float z=q.z+box.z%+f;
float edge=(z>0.?(length(float2(q.y/285.,z/700.))-1.)*285.:abs(q.y)-285.)-12.;  // the hole in the flowstone (ROOT in gate_mesh.py)
k=1.25*smoothstep(46.,42.,abs(q.x))*smoothstep(3.,-9.,edge);                      // an even slab, as if behind glass: its faces do not move
c=paint+float3(1.,.72,.36)*.15*exp(-abs(edge+9.)/13.);
""" % FROM


def gold():
    return k.veil('M_GoldenGate', GOLD_BOX, GOLD, 26., .97, 40, first=STROKES)


def burns(title, name):
    """Light function: a lamp that goes out with this number of MPC_Ancestor."""
    m = b.new_material(title)
    m.set_editor_property('material_domain', ue.MaterialDomain.MD_LIGHT_FUNCTION)
    k.out(k.custom(m, 'return (L*(.88+.07*sin(T*1.7)+.05*sin(T*4.3+sin(T*1.1)*2.))).xxx;', {'T': k.node(m, 'Time'), 'L': k.now(m, name)}), 'MP_EMISSIVE_COLOR')
    return k.finish(m)


def stand(mesh, material, name, folder, at, yaw=0.):
    a = b.register(actors.spawn_actor_from_class(ue.StaticMeshActor, V(*at), ue.Rotator(roll=0, pitch=0, yaw=yaw)), name, folder)
    a.static_mesh_component.set_static_mesh(mesh)
    a.static_mesh_component.set_material(0, material)
    return a


def mist(material, box, name, folder, x, y):
    a = b.register(actors.spawn_actor_from_class(ue.StaticMeshActor, V(x, y, FROM + box[2] / 2)), name, folder)
    c = a.static_mesh_component
    c.set_static_mesh(b.SHAPES['Cube'])
    c.set_material(0, material)
    c.set_cast_shadow(False)
    c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(V(*(v / 100. for v in box)))
    return a


def glow(name, folder, at, power, color, reach, size, function):
    g = k.lamp(name, folder, at, power, color, reach, size, None, 0.)
    g.point_light_component.set_light_function_material(function)
    g.point_light_component.set_editor_property('volumetric_scattering_intensity', 1.2)
    return g


def blue(meshes, stone, x, y):
    """The doorway in the cleft with its mist. stone: a material that is mapped from the world."""
    stand(meshes['SM_GateArch'], stone, 'GateArch', 'Gate', (x, y, 0))
    sill = stand(b.SHAPES['Cube'], stone, 'WalkSill', 'Gate', (x + 20, y, -14))  # unseen, but solid (build_journey.py): between the slabs of the doorway a foot got caught
    sill.set_actor_scale3d(V(3.8, 4.2, .6))
    sill.static_mesh_component.set_visibility(False)
    mist(k.veil('M_BlueGate', BLUE_BOX, BLUE, 26., .97, 40, ('Blue',)), BLUE_BOX, 'BlueGate', 'Gate', x, y)
    lit = burns('M_BlueGlow', 'Blue')
    for dx, z, power in ((-150, 210, 20.), (-170, 560, 12.), (150, 210, 16.), (170, 560, 9.)):
        glow('BlueGlow', 'Gate', (x + dx, y, z), power, SKY_BLUE, 1700, 90, lit)


def golden(meshes, rock, x, flicker):
    stand(meshes['SM_GateRoot'], rock, 'GateRoot', 'Gate', (x, 0, 0))
    mist(gold(), GOLD_BOX, 'GoldenGate', 'Gate', x, 0)
    for dx, y, z, power in ((-190, -110, 250, 22.), (-190, 120, 330, 22.), (-230, 0, 640, 26.)):
        glow('GoldGlow', 'Gate', (x + dx, y, z), power, (1., .58, .17), 2300, 90, flicker)  # far over the floor

