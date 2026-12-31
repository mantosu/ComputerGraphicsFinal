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
GOLD = SHEET % (FROM, 'float edge=(z>0.?(length(float2(q.y/285.,z/700.))-1.)*285.:abs(q.y)-285.)-12.;  // the hole in the flowstone (ROOT there)') + """
sheet=smoothstep(46.,42.,abs(q.x))*smoothstep(3.,-9.,edge);  // an even slab, as if behind glass: the mist moves in it, its faces do not
float3 g=float3(q.y/64.,z/190.-T*.06,q.x/120.+T*.03);  // fine veils that rise, all of nearly the same gold: large dark patches in it looked like a hide
float w2=f.fbm(g*.7), veil=smoothstep(.24,.78,.66*f.fbm(g+w2*1.9)+.34*f.fbm(g*float3(2.9,2.2,2.)+w2*3.-float3(0,T*.13,0)));
k=sheet*(.85+.55*veil);
c=lerp(float3(.078,.050,.019),float3(.250,.160,.062),veil)+float3(1.,.72,.36)*(.10*thread*veil+.26*rim*(.45+.7*run));
"""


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
    mist(k.veil('M_GoldenGate', GOLD_BOX, GOLD, 26., .97, 40), GOLD_BOX, 'GoldenGate', 'Gate', x, 0)
    for dx, y, z, power in ((-190, -110, 250, 22.), (-190, 120, 330, 22.), (-230, 0, 640, 26.)):
        glow('GoldGlow', 'Gate', (x + dx, y, z), power, (1., .58, .17), 2300, 90, flicker)  # far over the floor

