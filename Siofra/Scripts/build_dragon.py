"""Build L_SiofraLake: the round lake behind the cleft and three moments of Aldreth waking. Run inside Unreal Editor 5.6.

The colours stay those of the river: night blue, violet and teal from the stars, and the one fire the visitor lit.
Actors in Siofra/Act_D1 .. Act_D3 belong to one moment each; shoot.py shows them only to the cameras of that name.
Aldreth is put together in twin_mesh.py from two CC BY models (SourceAssets/CREDITS.md): one head awake, one asleep.
Needs the SM_Twin*, SM_Lake* and SM_Wanderer meshes and the materials that build_slice.py makes.
"""
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_blockout as b  # noqa: E402
import build_slice as s  # noqa: E402
import dragon_mesh as dm  # noqa: E402
import twin_mesh as tm  # noqa: E402

b.TAG = 'siofra_lake'
b.MAP = '/Game/Maps/L_SiofraLake'
b.MATS = '/Game/Dragon/Materials'
SLICE_MATS = '/Game/Slice/Materials/'
assets, actors, rot, node, custom, out, finish = b.assets, b.actors, s.rot, b.node, b.custom, b.out, b.finish
rng = s.rng = random.Random(909)
R = s.R = rng.uniform
V = ue.Vector

NOISE = """
struct F {
  float h(float3 p){ return frac(sin(dot(p,float3(127.1,311.7,74.7)))*43758.5453); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ float s=0,a=.5; for(int k=0;k<5;k++){ s+=a*n(p); p=p*2.03+7.1; a*=.5; } return s; }
} f;
"""


# ---------------------------------------------------------------- materials
def scalars(m, **values):
    return {k: node(m, 'ScalarParameter', 0, parameter_name=k, default_value=v) for k, v in values.items()}


def sky_material(pins=lambda m: scalars(m, Gather=0., Gain=1., Low=1.)):
    """A cave roof that is a night sky: near black overhead, indigo mist low down, and stars that never move.

    Gather draws some of the stars into one long winding thread, the first sign that something up there has a body.
    Low is the strength of the indigo low down. The mist hides it from the lens, but a mirror counts less mist and would show a white glare there.
    pins makes the nodes for them and for Gain; build_cine.py drives them from its timeline.
    """
    m = b.new_material('M_LakeStars', unlit=True, two_sided=True)
    out(custom(m, NOISE + """
float3 d=-normalize(V), A=normalize(float3(.80,-.10,.52));
float3 e1=normalize(cross(A,float3(0,0,1))), e2=cross(e1,A);
float3 col=lerp(float3(.030,.048,.125)*Low,float3(.003,.005,.016),smoothstep(-.02,.56,d.z));
float cloud=smoothstep(.40,.80,f.fbm(d*2.4+f.fbm(d*4.3)*.8));
float band=exp(-4.5*abs(d.y*.75+d.z*.45-.22+.14*sin(d.x*4.)));
col+=cloud*(.10+.62*band)*lerp(float3(.075,.060,.215),float3(.020,.100,.190),smoothstep(.36,.64,f.fbm(d*3.+3.)));
float ahead=dot(d,A), u=dot(d,e1)/ahead, v=dot(d,e2)/ahead;
float path=.15*sin(u*6.2+.6)*(1.-.35*u)+.10*u;
float body=smoothstep(-.66,-.42,u)*(1.-smoothstep(.34,.72,u));
float w=.012+.040*body;
float thread=Gather*step(0.,ahead)*exp(-(v-path)*(v-path)/(w*w))*smoothstep(-.72,-.6,u)*(1.-smoothstep(.62,.78,u));
thread*=.25+1.1*smoothstep(.30,.68,f.fbm(d*9.+5.));  // drifts and gaps, or it reads as a tube
col+=thread*float3(.010,.024,.055);
float crowd=smoothstep(.36,.72,f.fbm(d*5.5+11.));
for(int k=0;k<5;k++){
  float s=70.+k*75.;
  float3 p=d*s,c=floor(p);
  float3 o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float keep=step(.985-.050*crowd-.030*band-.34*thread,f.h(c+53.));
  float r=length(frac(p)-o)/s*1050.;
  col+=keep*exp(-r*r*1.5)*lerp(float3(.45,.62,1.),float3(.92,.94,1.),f.h(c+71.))*(.16+.10*thread+3.6*pow(f.h(c+97.),9.));
}
return col*smoothstep(-.30,-.06,d.z)*Gain;
""", dict({'V': node(m, 'CameraVectorWS')}, **pins(m))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def star_material():
    """The stars that hang in the cave itself, in front of its cliffs."""
    m = b.new_material('M_HangingStar', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    out(custom(m, 'return lerp(float3(.42,.62,1.),float3(.9,.95,1.),frac(K*7.))*(.30+5.*pow(K,9.));', {'K': node(m, 'PerInstanceRandom')}),
        'MP_EMISSIVE_COLOR')
    return finish(m)


def gas_material(pins=lambda m: scalars(m, From=-.2, Till=1., Gain=.5, Metre=900., Spark=2.)):
    """Glowing vapour on a shell: brightest where the shell faces the eye, gone at its outline, torn by drifting noise."""
    m = b.new_material('M_DragonGas', unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    out(custom(m, NOISE + """
float face=pow(abs(dot(normalize(N),normalize(V))),1.7);
float3 q=P/Metre; q.z-=T*.03;
float n=smoothstep(.36,.80,f.fbm(q+f.fbm(q*1.7+T*.02)*1.3));
float along=smoothstep(From,From+.10,U.y+.001)*(1.-smoothstep(Till-.15,Till,U.y));
float3 hue=lerp(float3(.10,.10,.34),float3(.04,.19,.36),smoothstep(.35,.65,f.fbm(q*.6+4.)));
float spark=pow(f.n(P/(Metre*.045)),26.);
return hue*face*n*along*Gain+spark*face*along*float3(.6,.8,1.)*Gain*Spark;""",
               dict({'P': node(m, 'WorldPosition'), 'V': node(m, 'CameraVectorWS'), 'N': node(m, 'VertexNormalWS'), 'T': node(m, 'Time'),
                     'U': node(m, 'TextureCoordinate')}, **pins(m))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def drake_normal():
    """The scales and folds that Hell Drake's author sculpted, as a normal map on the body's own uv."""
    folder = '/Game/Dragon/Textures'
    path = folder + '/T_HellDrake_Normal'
    if not assets.does_asset_exist(path):
        t = ue.AssetImportTask()
        for k, v in dict(filename=ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets/HellDrake/textures/normal.png', destination_path=folder,
                         destination_name='T_HellDrake_Normal', automated=True, replace_existing=True, save=False, async_=False).items():
            t.set_editor_property(k, v)
        b.tools.import_asset_tasks([t])
        x = ue.load_asset(path)
        x.set_editor_property('srgb', False)
        x.set_editor_property('compression_settings', ue.TextureCompressionSettings.TC_NORMALMAP)
        x.set_editor_property('flip_green_channel', True)  # glTF normals point up, Unreal's down
        assets.save_loaded_asset(x, False)
    return ue.load_asset(path)


def twin_material():
    """Stone hide over a body of night sky. Have says how much of the stone has settled; what has not still shows the stars."""
    m = b.new_material('M_TwinHide', two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('tangent_space_normal', False)
    p, n = node(m, 'WorldPosition'), node(m, 'VertexNormalWS')
    k = scalars(m, Have=1.2, FadeFrom=1e6, FadeOver=1000., Grain=0., Gain=1., Star=1.)
    look = {}
    for tag, name, metres in (('A', 'marble_rock_01', 9.), ('B', 'mossy_rock', 3.1)):
        for axis, uv in (('X', 'P.yz'), ('Y', 'P.xz'), ('Z', 'P.xy')):
            at = s.custom2(m, 'return %s/%f;' % (uv, metres * 100), {'P': p})
            look['D' + tag + axis] = s.sample(m, s.tex(name + '_Diffuse'), at)
            look['N' + tag + axis] = s.sample(m, s.tex(name + '_nor_dx'), at, 'NORMAL')
    big = s.sample(m, s.tex('brown_mud_Displacement'), s.world_uv(m, 23.), 'MASKS')
    skin = s.sample(m, drake_normal(), node(m, 'TextureCoordinate'), 'NORMAL')
    settled = NOISE + """
float have=Have-saturate((P.x-FadeFrom)/FadeOver)*1.1;
float q=f.fbm(P/760.)*.8+f.fbm(P/150.)*.25;
float stone=smoothstep(-.012,.012,have-q);
"""
    gate = {'P': p, 'Have': k['Have'], 'FadeFrom': k['FadeFrom'], 'FadeOver': k['FadeOver']}
    colors = {a: c for a, c in look.items() if a[0] == 'D'}
    out(custom(m, settled + """
float3 w=pow(abs(N),5.); w/=dot(w,1.);
float3 L=float3(.3,.59,.11);
float a=dot(DAX.rgb*w.x+DAY.rgb*w.y+DAZ.rgb*w.z,L), c=dot(DBX.rgb*w.x+DBY.rgb*w.y+DBZ.rgb*w.z,L);
float wet=saturate(1.-(P.z-20.-(G.r-.4)*240.)/160.);
float3 col=lerp(a,c,.45)*float3(.60,.80,1.08)*lerp(.55,1.1,G.r)*Gain*(1.-.55*Grain*saturate((1.-S.z)*2.2));
return col*lerp(1.,.45,wet)*stone;""", dict(gate, N=n, G=big, S=skin, Gain=k['Gain'], Grain=k['Grain'], **colors)), 'MP_BASE_COLOR')
    out(custom(m, 'float wet=saturate(1.-(P.z-20.-(G.r-.4)*240.)/160.); return lerp(.74,.24,wet);', {'P': p, 'G': big}, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, """
float3 w=pow(abs(N),5.); w/=dot(w,1.);
float2 x=(NAX.xy+NBX.xy*.8)*w.x, y=(NAY.xy+NBY.xy*.8)*w.y, z=(NAZ.xy+NBZ.xy*.8)*w.z;
float3 scale=mul(float3(S.xy*1.5,S.z),Parameters.TangentToWorld);
float3 base=normalize(lerp(N,scale,Grain));
return normalize(base+(float3(0,x.x,x.y)+float3(y.x,0,y.y)+float3(z.x,z.y,0))*lerp(.8,.5,Grain));""",
               dict({'N': n, 'S': skin, 'Grain': k['Grain']}, **{a: c for a, c in look.items() if a[0] == 'N'})), 'MP_NORMAL')
    out(custom(m, settled + """
float3 v=P/2100.-normalize(V)*4.2; v.x+=T*.05;
float cloud=smoothstep(.40,.78,f.fbm(v/1.9+f.fbm(v/1.1)*.8));
float3 col=float3(.004,.012,.034)+cloud*lerp(float3(.05,.055,.21),float3(.02,.12,.25),smoothstep(.35,.62,f.fbm(v/2.4+3.)))*.55;
for(int i=0;i<3;i++){
  float e=.30+i*.21;
  float3 c=floor(v/e), o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float r=length(frac(v/e)-o)*e;
  col+=step(.72,f.h(c+53.))*exp(-r*r*2600.)*float3(.7,.9,1.)*(1.+7.*pow(f.h(c+97.),5.));
}
float rim=exp(-abs(have-q)*95.)*.45;
float vein=pow(saturate(1.-abs(f.fbm(P/420.+7.)-.5)*34.),3.)*smoothstep(.50,.66,f.fbm(P/900.+2.));
return (1.-stone)*col*1.5+rim*float3(.05,.16,.36)*step(have,1.1)+stone*vein*float3(.03,.12,.27)*Star;""",
               dict(gate, V=node(m, 'CameraVectorWS'), T=node(m, 'Time'), Star=k['Star'])), 'MP_EMISSIVE_COLOR')
    return finish(m)


def plain(name, col, rough):
    m = b.new_material(name)
    m.set_editor_property('used_with_nanite', True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(*col, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=rough), 'MP_ROUGHNESS')
    return finish(m)


def slice_materials():
    """What the river bank's materials already give us."""
    m = {k: ue.load_asset(SLICE_MATS + 'MI_' + k) for k in ('coastal_cliff_02', 'mountainside', 'rock_moss_set_01', 'rock_moss_set_02', 'Stone', 'Brazier')}
    m.update({k: ue.load_asset(SLICE_MATS + 'M_' + k) for k in ('Ground', 'Mote', 'Flame', 'Coal', 'Ember', 'FlameProxy')},
             Water=ue.load_asset(SLICE_MATS + 'M_RiverWater'), Flicker=ue.load_asset(SLICE_MATS + 'M_FireFlicker'))
    missing = [k for k, v in m.items() if not v]
    if missing:
        raise RuntimeError('materials missing: %s' % missing)
    m['FarRock'] = s.instance('MI_FarRock', m['mountainside'].get_editor_property('parent'),
                              {k: ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(m['mountainside'], k) for k in ('Diffuse', 'Normal', 'Rough')},
                              dict(Desat=.9, Moss=0., Bright=.16, Detail=.8), (.62, .74, 1.))
    return m


def build_materials():
    m = slice_materials()
    sky, gas, hide = sky_material(), gas_material(), twin_material()
    form = dict(Have=.60, Gain=.42, FadeFrom=TWIN[2][0][0] - 3600., FadeOver=5200.)
    whole = dict(Have=1.2, Gain=.46, FadeFrom=TWIN[3][0][0] + 300., FadeOver=6400.)  # the far end is still night sky
    m.update(
        Sky1=s.instance('MI_LakeStars_1', sky, None, dict(Gather=1., Gain=1.)), Sky2=s.instance('MI_LakeStars_2', sky, None, dict(Gather=0., Gain=.9)),
        Sky3=s.instance('MI_LakeStars_3', sky, None, dict(Gather=0., Gain=.9)), Star=star_material(),
        Skin2=s.instance('MI_TwinSkin_2', hide, None, dict(form, Grain=1.)), Skin3=s.instance('MI_TwinSkin_3', hide, None, dict(whole, Grain=1.)),
        Hide2=s.instance('MI_TwinHide_2', hide, None, form), Hide3=s.instance('MI_TwinHide_3', hide, None, whole),
        Horn2=s.instance('MI_TwinHorn_2', hide, None, dict(form, Gain=.55)), Horn3=s.instance('MI_TwinHorn_3', hide, None, dict(whole, Gain=.60, Star=0.)),
        Vapour2=s.instance('MI_TwinVapour_2', gas, None, dict(Gain=.34, Metre=700., Till=1.02, Spark=.6)),
        Vapour3=s.instance('MI_TwinVapour_3', gas, None, dict(Gain=.16, Metre=700., Till=1.02, Spark=.3)),
        Eyes=eye_material(), Cloak=plain('M_Cloak', (.018, .020, .026), .85))
    return m


# ---------------------------------------------------------------- the lake
def part(name, mat, folder, at=(0, 0, 0), r=None, size=1., shadow=True):
    a = actors.spawn_actor_from_class(ue.StaticMeshActor, V(*at), r or rot())
    a.set_actor_scale3d(V(size, size, size))
    c = a.static_mesh_component
    c.set_static_mesh(s.G[name])
    c.set_material(0, s.M[mat])
    c.set_cast_shadow(shadow)
    b.register(a, name, folder)
    return c


ACTS = (1, 2, 3)  # each has a sky of its own


def build_lake():
    part('SM_LakeBed', 'Ground', 'Lake')
    part('SM_LakeBedNear', 'Ground', 'Lake')
    b.put('Plane', 'Water', 'Lake', (0, 0, 0), (52000, 52000, 100), label='LakeSurface', shadow=False)
    for act in ACTS:
        c = b.put('Sphere', 'Sky%d' % act, 'Act_D%d' % act, (b.DOME[0] - 9000, 0, 0), (56000, 56000, 32000), label='StarCeiling', shadow=False).static_mesh_component
        c.set_editor_property('affect_dynamic_indirect_lighting', False)
        c.set_editor_property('affect_distance_field_lighting', False)
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)

    # Walls all round, low ahead so that the sky comes down to the water
    slab, cliff = s.S['mountainside'][0], s.S['coastal_cliff_02'][0]
    for i in range(30):
        t = math.radians(-174 + 348 * i / 29.)
        ahead = math.exp(-(t / .95) ** 2)
        d = R(11800, 13800) + 2500 * ahead
        s.place(slab, 'mountainside', 'Walls', d * math.cos(t), d * math.sin(t), -900 - 700 * ahead, rot(0, R(-8, 8), 90 + math.degrees(t) + R(-20, 20)),
                R(4.4, 6.6) * (1 - .30 * ahead), 'LakeWall')
    for i in range(34):  # a second range behind, open ahead where the mist shines through
        t = math.radians(-120 + 240 * i / 33.)
        d = R(17500, 20500)
        s.place(slab, 'FarRock', 'Walls', d * math.cos(t), d * math.sin(t), -1500 - 1500 * math.exp(-(t / .55) ** 2), rot(0, R(-10, 10), 90 + math.degrees(t) + R(-24, 24)),
                R(5.6, 8.), 'FarRange')
    for i in range(15):  # the roof shows itself only as teeth against the stars
        t = math.radians(-78 + 156 * i / 14. + R(-4, 4))
        d = R(13500, 17000)
        s.place(slab, 'FarRock', 'Roof', d * math.cos(t), d * math.sin(t), R(17600, 19000), rot(180 + R(-8, 8), R(-8, 8), 90 + math.degrees(t) + R(-30, 30)), R(3.4, 5.6), 'RoofRock')
    # What is left of the city: an aqueduct on the left, single piers out in the mist
    box = s.G['SM_Lintel'].get_bounding_box()
    k = 1.25
    span = (box.max.x - box.min.x) * k * .97
    x, y, yaw = 9300., -7600., 62.
    dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for i in range(9):
        px, py = x + dx * span * i, y + dy * span * i
        whole = i not in (3, 6)
        s.place(s.G[('SM_ColumnA', 'SM_ColumnB')[i % 2] if whole else 'SM_ColumnBrokenA'], 'Stone', 'City', px, py, 250, rot(R(-1, 1), R(-1, 1), R(0, 360)), k, 'AqueductPier')
        if i in (0, 1, 4, 7):
            s.place(s.G['SM_Lintel'], 'Stone', 'City', px + dx * span / 2, py + dy * span / 2, 250 + 3187 * k, rot(0, 0, yaw), k, 'AqueductBeam')
    for px, py, k in ((12800, 5200, 2.1), (14600, 2900, 2.6), (11800, 7900, 1.7), (15200, -900, 2.3)):
        s.place(s.G['SM_ColumnBrokenB' if k > 2.5 else 'SM_ColumnA'], 'Stone', 'City', px, py, -200, rot(R(-2, 2), R(-2, 2), R(0, 360)), k, 'FarPier')
    hanging_stars()
    for i in range(17):
        t = math.radians(-150 + 300 * i / 16. + R(-6, 6))
        d = R(8900, 10100)
        x, y = d * math.cos(t), d * math.sin(t)
        s.place(cliff, 'coastal_cliff_02', 'Walls', x, y, -330, rot(R(-3, 3), R(-3, 3), math.degrees(t) + 90 + R(-8, 8)), R(.55, .95), 'Ledge')
        for _ in range(7):
            k, a = R(1.4, 3.4), t + R(-.17, .17)
            e = d - R(-200, 900)
            s.place(rng.choice(s.S['rock_moss_set_01']), 'rock_moss_set_01', 'Walls', e * math.cos(a), e * math.sin(a), dm.bed(e * math.cos(a), e * math.sin(a), False) - 60 * k,
                    rot(R(-25, 25), R(-25, 25), R(0, 360)), k, 'LedgeRock')

    # The ring of the temple that stood in the water
    for i in range(16):
        t = 2 * math.pi * (i + .5) / 16
        x, y = 4700 * math.cos(t), 4700 * math.sin(t)
        if i in (0, 1, 15):  # where Aldreth stands, only stumps are left
            s.place(s.G['SM_ColumnBrokenB'], 'Stone', 'Ring', x, y, -330, rot(R(-6, 6), R(-6, 6), R(0, 360)))
            continue
        kind = ('SM_ColumnA', 'SM_ColumnBrokenA', 'SM_ColumnB', 'SM_ColumnBrokenB', 'SM_ColumnBrokenA', 'SM_ColumnA', 'SM_ColumnBrokenB', 'SM_ColumnB')[(i * 5) % 8]
        s.place(s.G['SM_Plinth'], 'Stone', 'Ring', x, y, -70, rot(R(-3, 3), R(-3, 3), math.degrees(t) + R(-6, 6)))
        s.place(s.G[kind], 'Stone', 'Ring', x, y, -14, rot(R(-3.5, 3.5), R(-3.5, 3.5), R(0, 360)))
    for x, y, yaw, k in ((2600, -1500, 34, .9), (3300, 1900, -40, 1.), (1500, 2300, 80, .8), (900, -2500, -15, .9)):
        s.place(s.G['SM_Drum'], 'Stone', 'Ring', x, y, 40, rot(0, 0, yaw), k, 'FallenDrum').set_actor_rotation(rot(90 + R(-8, 8), 0, yaw), False)

    # Paved way to the pillar, and a round floor under it
    stones = {'SM_PavingA': [], 'SM_PavingB': []}

    def slabstone(x, y, yaw, low=0.):
        name = rng.choice(sorted(stones))
        stones[name].append(s.transform(s.G[name], x + R(-10, 10), y + R(-10, 10), R(-34, -26) - low, rot(R(-1.6, 1.6), R(-1.6, 1.6), yaw + R(-4, 4)), 1.))

    for i in range(24):
        for lane in (-1, 0, 1):
            x = -640 - i * 345
            if rng.random() > (.06 if lane == 0 else .20 + .012 * i):
                slabstone(x, lane * 318 + 12 * math.sin(i), 0, R(0, 26) if lane else 0)
    slabstone(0, 0, 10)
    for ring, count in ((330, 6), (650, 12)):
        for i in range(count):
            t = 360 * i / count
            if ring < 400 or rng.random() > .14:
                slabstone(ring * math.cos(math.radians(t)), ring * math.sin(math.radians(t)), t + 90)
    for name, t in stones.items():
        s.scatter(s.G[name], 'Stone', 'Way', t)

    pebbles = {m: [] for m in s.S['rock_moss_set_02']}
    for _ in range(4200):
        x, y = R(-2100, 900), rng.gauss(0, 700)
        z = dm.bed(x, y)
        k = .03 + .26 * rng.random() ** 5
        pebbles[rng.choice(sorted(pebbles, key=lambda m: m.get_name()))].append(
            s.transform(rng.choice(s.S['rock_moss_set_02']), x, y, z - 22 * k, rot(R(-30, 30), R(-30, 30), R(0, 360)), k))
    for m, t in pebbles.items():
        s.scatter(m, 'rock_moss_set_02', 'Stones', t)
    for _ in range(34):
        x, y = R(-1500, 5200), rng.choice((-1, 1)) * R(760, 3800)
        k = .3 + 1.6 * rng.random() ** 2.4
        s.place(rng.choice(s.S['rock_moss_set_01']), 'rock_moss_set_01', 'Stones', x, y, dm.bed(x, y, False) - 45 * k, rot(R(-14, 14), R(-14, 14), R(0, 360)), k)

    s.fire(0, 0, 18)
    part('SM_Wanderer', 'Cloak', 'Visitor', WHO, rot(0, 0, 4))


WHO = (-330, 120, 17)
CLOSE_UPS = ((-300, -2600, 2700), (1500, -9600, 1500))  # lenses away from the visitor's path, where nearby stars would look like snow
NEARER = 0.  # and how near they may be to one, as a share of the distance they were sized for


def hanging_stars():
    """Points of light all through the cave, sized to stay a pixel or two wide from the way in."""
    t = []
    while len(t) < 5200:
        a, d = R(-1.45, 1.45), 1500 + 13500 * rng.random() ** .8
        x, y = -1200 + d * math.cos(a), d * math.sin(a)
        z = 60 + d * (.02 + 1.05 * rng.random() ** 1.5)
        if math.sin(x / 1700. + 2.) + math.sin(y / 1300.) + math.sin(z / 1100. + x / 2600.) < R(-1.6, 1.6):
            continue  # they hang in drifts, not evenly
        k = math.dist((x, y, z), (-1200, 0, 170)) * (.55 + 1.7 * rng.random() ** 9) / 57800.
        t.append(ue.Transform(V(x, y, z), rot(), V(k, k, k)))
    def far(p):  # a star made for the way in is a snowball for a lens that comes much nearer to it
        need = max(2600., NEARER * math.dist(p, (-1200, 0, 170)))
        return all(math.dist(p, e) > need for e in CLOSE_UPS)
    clear = [q for q in t if far((q.translation.x, q.translation.y, q.translation.z))]
    s.scatter(b.SHAPES['Sphere'], 'Star', 'Stars', clear, shadow=False)


def build_light():
    b.build_light()
    named = {a.get_actor_label(): a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG)}
    key = named['CeilingGlow']
    key.set_actor_rotation(rot(0, -34, 62), False)
    c = key.get_component_by_class(ue.DirectionalLightComponent)
    c.set_intensity(2.6)
    c.set_light_color(ue.LinearColor(.60, .77, 1, 1))
    c.set_editor_property('volumetric_scattering_intensity', .9)
    c.set_editor_property('light_source_angle', 2.5)
    named['StarAmbient'].set_actor_location(V(-1500, 0, 900), False, False)
    named['StarAmbient'].light_component.set_intensity(3.)
    q = named['Grade'].get_editor_property('settings')
    for k, v in dict(color_saturation=ue.Vector4(1.1, 1.1, 1.1, 1), color_contrast=ue.Vector4(1.12, 1.12, 1.12, 1), auto_exposure_bias=1.2).items():
        q.set_editor_property('override_' + k, True)
        q.set_editor_property(k, v)
    named['Grade'].set_editor_property('settings', q)
    c = named['CaveMist'].component
    c.set_fog_density(.034)
    c.set_fog_height_falloff(.10)  # indigo mist stands between the ruins and thins out towards the roof
    c.set_editor_property('fog_inscattering_luminance', ue.LinearColor(.050, .088, .235, 1))


def lamp(folder, label, at, power, radius, col=(.22, .62, 1.), aim=None, cone=30., size=200.):
    kind = ue.SpotLight if aim else ue.PointLight
    a = b.register(actors.spawn_actor_from_class(kind, V(*at), ue.MathLibrary.find_look_at_rotation(V(*at), V(*aim)) if aim else rot()), label, folder)
    c = a.get_component_by_class(ue.LightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(power)
    c.set_light_color(ue.LinearColor(*col, 1))
    c.set_attenuation_radius(radius)
    c.set_source_radius(size)
    c.set_editor_property('specular_scale', 0.)
    c.set_editor_property('volumetric_scattering_intensity', 0. if aim else .6)
    if aim:
        c.set_editor_property('inner_cone_angle', cone * .5)
        c.set_editor_property('outer_cone_angle', cone)
    return c


def drops(folder, count, spread, high):
    """The lake is letting go of its water."""
    t = []
    for _ in range(count):
        a, d = R(0, 2 * math.pi), 260 + spread * rng.random() ** 1.3
        k = R(.006, .020) * (1 + d / 2600.)
        if d * math.cos(a) < -500:
            continue  # not in front of the lens
        t.append(ue.Transform(V(d * math.cos(a) - 200, d * math.sin(a), 8 + high * rng.random() ** 2.2), rot(), V(k, k, k * R(1.2, 4.))))
    s.scatter(b.SHAPES['Sphere'], 'Mote', folder, t, shadow=False)


# ---------------------------------------------------------------- Aldreth
TALL = 14.  # the meshes are a hundredth of a drake unit to the cm; at this size the raised head stands 44 m over the lake
TWIN = {2: ((9000., 1000., -760.), 192.), 3: ((7900., 900., -10.), 194.)}  # where the feet stand, and the heading


def twin_world(act, p):
    """Drake units to stage."""
    at, yaw = TWIN[act]
    a, k = math.radians(yaw), TALL * 100.
    return at[0] + k * (p[0] * math.cos(a) - p[1] * math.sin(a)), at[1] + k * (p[0] * math.sin(a) + p[1] * math.cos(a)), at[2] + k * p[2]


def on_head(act, which, p):
    """A point given on the elder dragon itself, wherever that head has got to."""
    return twin_world(act, tm.bender(which)(p))


def build_dragon(act):
    folder = 'Act_D%d' % act
    at, yaw = TWIN[act]
    r = rot(0, 0, yaw)
    for name, mat in (('SM_TwinBody', 'Skin'), ('SM_TwinHeadA', 'Hide'), ('SM_TwinHeadB', 'Hide'), ('SM_TwinHorns', 'Horn')):
        part(name, mat + str(act), folder, at, r, TALL)
    part('SM_DragonGasTwin', 'Vapour%d' % act, folder, at, r, TALL, False)
    if act == 3:  # only one of the two is awake
        part('SM_TwinEyesA', 'Eyes', folder, at, r, TALL, False)


def eye_material():
    m = b.new_material('M_TwinEyes', unlit=True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(2.2, 6.0, 11., 1)), 'MP_EMISSIVE_COLOR')
    return finish(m)


def rising_stones(act, streams, count):
    """Boulders torn out of the lake bed, on their way up to become hide."""
    rocks = {m: [] for m in s.S['rock_moss_set_01']}
    keys = sorted(rocks, key=lambda m: m.get_name())
    for (x0, y0), target, wide in streams:
        for _ in range(count):
            f = rng.random() ** 1.25
            bow = math.sin(math.pi * f)
            x = x0 + (target[0] - x0) * f + rng.gauss(0, wide) * (.35 + bow)
            y = y0 + (target[1] - y0) * f + rng.gauss(0, wide) * (.35 + bow) + 700 * bow
            z = 60 + target[2] * f ** 1.35 + R(-100, 100) * f
            k = (.35 + 2.7 * rng.random() ** 3) * (1 - .25 * f)
            rocks[rng.choice(keys)].append(ue.Transform(V(x, y, z), rot(R(0, 360), R(-80, 80), R(0, 360)), V(k, k, k)))
    for m, t in rocks.items():
        if t:
            s.scatter(m, 'rock_moss_set_01', 'Act_D%d' % act, t)


def build_acts():
    drops('Act_D1', 900, 3600, 520)
    lamp('Act_D1', 'PoleGlow', (9000, -800, 5200), 9000, 16000, aim=(-300, 0, 0), cone=40.)

    build_dragon(2)
    drops('Act_D2', 700, 4200, 900)
    back = twin_world(2, (.1, 0, 1.9))
    rising_stones(2, (((6800, -4200), back, 380), ((6900, 3900), twin_world(2, (.6, -.6, 1.6)), 360), ((8600, -4600), twin_world(2, (-.6, 0, 1.7)), 330)), 70)
    lamp('Act_D2', 'HeadFill', (1500, -3600, 6600), 17000, 17000, (.50, .70, 1.), aim=on_head(2, 'A', (12, .4, 15)), cone=30.)
    lamp('Act_D2', 'BackRim', (15000, 5200, 8600), 26000, 15000, (.26, .60, 1.), aim=back, cone=46.)

    build_dragon(3)
    drops('Act_D3', 700, 3000, 700)
    brow, asleep = on_head(3, 'A', (15, .4, 18)), on_head(3, 'B', (13, .4, 17))
    lamp('Act_D3', 'HeadFill', (-1500, -5200, 5200), 9000, 13000, (.50, .70, 1.), aim=brow, cone=26.)
    lamp('Act_D3', 'SleeperFill', (-800, 5200, 3400), 3200, 11000, (.46, .66, 1.), aim=asleep, cone=26.)
    lamp('Act_D3', 'BackRim', (12600, -5200, 8200), 30000, 14000, (.24, .58, 1.), aim=twin_world(3, (.6, .2, 2.2)), cone=44.)
    lamp('Act_D3', 'ChestFill', (600, -400, 260), 2600, 9000, (.34, .56, 1.), aim=twin_world(3, (.8, 0, 1.0)), cone=34.)
    for y in (-1.6, 2.4):
        lamp('Act_D3', 'EyeGlow', on_head(3, 'A', (14.9, y, 19.3)), 9, 600, size=30.)


def build_cameras():
    s.cam('Shot_D1_Stir', (-1180, -300, 175), (1500, -60, 900), 13)
    s.cam('Shot_D2_Form', (-1250, -330, 170), (6500, 200, 2150), 14)
    s.cam('Shot_D3_Face', (-1900, -340, 185), (2600, 260, 1750), 14)
    s.cam('Shot_D3_Head', CLOSE_UPS[0], on_head(3, 'A', (12, .4, 17)), 20)
    s.cam('Shot_D3_Side', CLOSE_UPS[1], twin_world(3, (.8, 0, 1.35)), 17)
    b.register(actors.spawn_actor_from_class(ue.PlayerStart, V(-1500, 0, 130)), 'PlayerStart', 'Gameplay')


def main():
    b.open_level()
    s.G = s.import_generated()
    s.S = s.load_scans()
    b.M = s.M = build_materials()
    for step in (build_lake, build_light, build_acts, build_cameras):
        step()
        ue.log('SIOFRA step done: ' + step.__name__)
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + b.MAP)
    ue.log('SIOFRA dragon saved, actors: %d' % len(actors.get_all_level_actors()))


if __name__ == '__main__':  # build_cine.py imports the helpers above
    main()
