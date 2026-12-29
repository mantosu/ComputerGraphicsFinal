"""Build L_SiofraLake: the round lake behind the cleft and three moments of Zhulong waking. Run inside Unreal Editor 5.6.

The colours stay those of the river: night blue, violet and teal from the stars, and the one fire the visitor lit.
Actors in Siofra/Act_D1 .. Act_D3 belong to one moment each; shoot.py shows them only to the cameras of that name.
Needs the SM_Dragon*, SM_Lake* and SM_Wanderer meshes and the materials that build_slice.py makes.
"""
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_blockout as b  # noqa: E402
import build_slice as s  # noqa: E402
import dragon_mesh as dm  # noqa: E402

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


def sky_material():
    """A cave roof that is a night sky: near black overhead, indigo mist low down, and stars that never move.

    Gather draws some of the stars into one long winding thread, the first sign that something up there has a body.
    """
    m = b.new_material('M_LakeStars', unlit=True, two_sided=True)
    out(custom(m, NOISE + """
float3 d=-normalize(V), A=normalize(float3(.80,-.10,.52));
float3 e1=normalize(cross(A,float3(0,0,1))), e2=cross(e1,A);
float3 col=lerp(float3(.030,.048,.125),float3(.003,.005,.016),smoothstep(-.02,.56,d.z));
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
""", dict({'V': node(m, 'CameraVectorWS')}, **scalars(m, Gather=0., Gain=1.))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def star_material():
    """The stars that hang in the cave itself, in front of its cliffs."""
    m = b.new_material('M_HangingStar', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    out(custom(m, 'return lerp(float3(.42,.62,1.),float3(.9,.95,1.),frac(K*7.))*(.30+5.*pow(K,9.));', {'K': node(m, 'PerInstanceRandom')}),
        'MP_EMISSIVE_COLOR')
    return finish(m)


def core_material(name, metre, gain, masked):
    """Night sky that has taken a body. Masked, it frays into wisps between Near and Far along V."""
    m = b.new_material(name, unlit=True, two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'P': node(m, 'WorldPosition'), 'V': node(m, 'CameraVectorWS'), 'T': node(m, 'Time'), 'N': node(m, 'VertexNormalWS')}
    out(custom(m, NOISE + """
float K=%f;
float3 q=P/K-normalize(V)*4.2; q.x+=T*.05;
float cloud=smoothstep(.40,.78,f.fbm(q/1.9+f.fbm(q/1.1)*.8));
float3 col=float3(.004,.012,.034)+cloud*lerp(float3(.06,.06,.24),float3(.02,.15,.30),smoothstep(.35,.62,f.fbm(q/2.4+3.)))*.7;
for(int k=0;k<3;k++){
  float s=.30+k*.21;
  float3 c=floor(q/s), o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float r=length(frac(q/s)-o)*s;
  col+=step(.72,f.h(c+53.))*exp(-r*r*2600.)*float3(.7,.9,1.)*(1.+7.*pow(f.h(c+97.),5.));
}
return col*%f;""" % (metre * 100., gain), pins), 'MP_EMISSIVE_COLOR')
    if masked:
        m.set_editor_property('blend_mode', ue.BlendMode.BLEND_MASKED)
        out(custom(m, NOISE + """
float have=1.-smoothstep(Near,Far,U.y);
return f.fbm(P/520.)*.9+.08<have?1.:0.;""", dict({'P': pins['P'], 'U': node(m, 'TextureCoordinate')}, **scalars(m, Near=.55, Far=1.)), scalar=True),
            'MP_OPACITY_MASK')
    return finish(m)


def gas_material():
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
                     'U': node(m, 'TextureCoordinate')}, **scalars(m, From=-.2, Till=1., Gain=.5, Metre=900., Spark=2.))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def plain(name, col, rough):
    m = b.new_material(name)
    m.set_editor_property('used_with_nanite', True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(*col, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=rough), 'MP_ROUGHNESS')
    return finish(m)


def build_materials():
    m = {k: ue.load_asset(SLICE_MATS + 'MI_' + k) for k in ('coastal_cliff_02', 'mountainside', 'rock_moss_set_01', 'rock_moss_set_02', 'Stone', 'Brazier')}
    m.update({k: ue.load_asset(SLICE_MATS + 'M_' + k) for k in ('Ground', 'Mote', 'Flame', 'Coal', 'Ember', 'FlameProxy')},
             Water=ue.load_asset(SLICE_MATS + 'M_RiverWater'), Flicker=ue.load_asset(SLICE_MATS + 'M_FireFlicker'))
    missing = [k for k, v in m.items() if not v]
    if missing:
        raise RuntimeError('materials missing: %s' % missing)
    sky, core, gas = sky_material(), core_material('M_DragonCore', 24., 1.5, True), gas_material()
    stone = m['Stone'].get_editor_property('parent')
    look = {'Diffuse': s.tex('marble_rock_01_Diffuse'), 'Normal': s.tex('marble_rock_01_nor_dx'), 'Rough': s.tex('marble_rock_01_Rough')}
    m.update(
        Sky1=s.instance('MI_LakeStars_1', sky, None, dict(Gather=1., Gain=1.)), Sky2=s.instance('MI_LakeStars_2', sky, None, dict(Gather=0., Gain=.9)),
        Sky3=s.instance('MI_LakeStars_3', sky, None, dict(Gather=0., Gain=.9)), Star=star_material(),
        FarRock=s.instance('MI_FarRock', m['mountainside'].get_editor_property('parent'),
                           {k: ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(m['mountainside'], k) for k in ('Diffuse', 'Normal', 'Rough')},
                           dict(Desat=.9, Moss=0., Bright=.16, Detail=.8), (.62, .74, 1.)),
        Core2=s.instance('MI_DragonCore_2', core, None, dict(Near=.30, Far=.95)), Core3=s.instance('MI_DragonCore_3', core, None, dict(Near=.60, Far=1.05)),
        Gas2A=s.instance('MI_DragonGas_2A', gas, None, dict(Gain=.42, Metre=1000.)), Gas2B=s.instance('MI_DragonGas_2B', gas, None, dict(Gain=.26, Metre=1900.)),
        Gas3A=s.instance('MI_DragonGas_3A', gas, None, dict(From=.25, Gain=.20, Metre=1000.)), Gas3B=s.instance('MI_DragonGas_3B', gas, None, dict(From=.35, Gain=.28, Metre=1900.)),
        Mane=s.instance('MI_DragonGas_Mane', gas, None, dict(Gain=.55, Metre=420., Till=1.02, Spark=0.)),
        Whisker=s.instance('MI_DragonGas_Whisker', gas, None, dict(Gain=.62, Metre=600., Till=1.02, Spark=0.)),
        Eyes=core_material('M_DragonEyes', 2.6, 2.2, False),
        Hide=s.cleft_material('M_DragonHide', (7., 2.2), .85, .75, 0., 1., 1.5, (.60, .80, 1.08)),
        Scale=s.instance('MI_DragonScale', stone, look, dict(Tiling=.34, Desat=.8, Moss=0., Bright=.42), (.56, .78, 1.)),
        Tooth=s.cleft_material('M_DragonTooth', (6., 1.6), 1.7, .7, 0., .85, .35, (.88, .94, 1.)), Cloak=plain('M_Cloak', (.018, .020, .026), .85))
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


def build_lake():
    part('SM_LakeBed', 'Ground', 'Lake')
    part('SM_LakeBedNear', 'Ground', 'Lake')
    b.put('Plane', 'Water', 'Lake', (0, 0, 0), (52000, 52000, 100), label='LakeSurface', shadow=False)
    for act in (1, 2, 3):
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
    s.scatter(b.SHAPES['Sphere'], 'Star', 'Stars', t, shadow=False)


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


# ---------------------------------------------------------------- Zhulong
HEAD_PLATES = dm.head_plates()


def build_dragon(act, whole, drift):
    """whole(t): share of the hide that is in place at t along the body; drift: how far loose plates still hang off, cm."""
    folder = 'Act_D%d' % act
    at, pitch, yaw = dm.HEAD[act]
    r = rot(0, pitch, yaw)
    for name, mat in (('Skull', 'Hide'), ('Jaw', 'Hide'), ('Crown', 'Hide'), ('Antlers', 'Hide'), ('Teeth', 'Tooth')):
        part('SM_Dragon' + name, mat, folder, at, r, dm.SIZE)
    part('SM_DragonEyes', 'Eyes', folder, at, r, dm.SIZE, False)
    part('SM_DragonGasWhiskers', 'Whisker', folder, at, r, dm.SIZE, False)
    part('SM_DragonGasMane', 'Mane', folder, at, r, dm.SIZE, False)
    part('SM_DragonCore%d' % act, 'Core%d' % act, folder, shadow=False)
    for shell in 'AB':
        part('SM_DragonGas%d%s' % (act, shell), 'Gas%d%s' % (act, shell), folder, shadow=False)

    plates, thorns, row = {i: [] for i in range(3)}, [], 0
    make = ue.MathLibrary.make_rot_from_xz
    line = dm.frames(act, 40.)
    run, last = 0., -1e9
    for k in range(1, len(line)):
        p, t, up, side, f = line[k]
        run += math.dist(p, line[k - 1][0])
        g = dm.girth(f)
        size = g / 780.
        if run - last < 205 * size:
            continue
        last = run
        row += 1
        have = whole(f)
        for j in range(15):
            if rng.random() > have:
                continue
            a = 2 * math.pi * (j + .5 * (row & 1)) / 15 + R(-.03, .03)
            n = [side[m] * math.cos(a) + up[m] * math.sin(a) for m in range(3)]
            loose = max(0., rng.gauss(0, 1)) * drift * (1.15 - have) ** 1.5 if have < .97 else 0.
            lift = .17 + R(-.03, .05)
            x = [t[m] + n[m] * lift for m in range(3)]
            z = [n[m] - t[m] * lift for m in range(3)]
            q = [p[m] + n[m] * (g * .97 + loose) for m in range(3)]
            turn = make(V(*x), V(*z))
            if loose > 60:
                turn = ue.MathLibrary.compose_rotators(rot(R(-50, 50), R(-50, 50), R(-50, 50)), turn)
            k2 = size * R(.94, 1.10)
            plates[rng.randrange(3)].append(ue.Transform(V(*q), turn, V(k2, k2, k2)))
        if row % 2 == 0 and rng.random() < have:
            tip = 1. + .35 * math.sin(row * .9)
            thorns.append(ue.Transform(V(*(p[m] + up[m] * g * .96 for m in range(3))), make(V(*t), V(*up)), V(size, size * 1.1, size * tip)))
    # The same scales on the head, smaller towards the nose
    zero = dm.head_world(act, (0, 0, 0))

    def turned(v):
        return [(a - o) / dm.SIZE for a, o in zip(dm.head_world(act, v), zero)]

    for p, back, n, size in HEAD_PLATES:
        t, up = turned(back), turned(n)
        lift = .10 + R(-.03, .05)
        k = size * dm.SIZE / 420.
        plates[rng.randrange(3)].append(ue.Transform(V(*dm.head_world(act, p)), make(V(*(t[m] + up[m] * lift for m in range(3))), V(*(up[m] - t[m] * lift for m in range(3)))),
                                                     V(k, k * .92, k)))
    for i, t in plates.items():
        s.scatter(s.G['SM_DragonScale%d' % i], 'Scale', folder, t)
    s.scatter(s.G['SM_DragonThorn'], 'Scale', folder, thorns)
    ue.log('SIOFRA act %d: %d plates, %d thorns' % (act, sum(map(len, plates.values())), len(thorns)))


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

    build_dragon(2, lambda f: 1.05 - 1.15 * dm.smooth(.10, .62, f), 520.)
    drops('Act_D2', 700, 4200, 900)
    rising_stones(2, (((5200, -2600), (13800, -6000, 3900), 420), ((6400, 1500), (12600, 700, 5000), 380), ((3600, -3600), (10400, -7000, 4500), 330)), 85)
    lamp('Act_D2', 'HeadFill', (1500, 3200, 7600), 34000, 16000, (.50, .70, 1.), aim=dm.HEAD[2][0], cone=26.)
    lamp('Act_D2', 'VortexRim', (15500, -2600, 9800), 24000, 14000, (.26, .60, 1.), aim=(10500, -2800, 4800), cone=48.)

    build_dragon(3, lambda f: 1.05 - 1.1 * dm.smooth(.55, .92, f), 420.)
    drops('Act_D3', 700, 3000, 700)
    lamp('Act_D3', 'HeadFill', (-900, -4800, 3900), 2400, 11000, (.50, .70, 1.), aim=dm.head_world(3, (70, 0, 0)), cone=26.)
    lamp('Act_D3', 'NapeRim', (6800, 3600, 5600), 24000, 11000, (.24, .58, 1.), aim=dm.head_world(3, (-20, 0, 40)), cone=34.)
    lamp('Act_D3', 'Throat', dm.head_world(3, (40, 0, -46)), 60, 1500, size=60.)


def build_cameras():
    s.cam('Shot_D1_Stir', (-1180, -300, 175), (1500, -60, 900), 13)
    s.cam('Shot_D2_Form', (-1250, -330, 170), (6500, -900, 2350), 13)
    s.cam('Shot_D3_Face', (-1250, -300, 165), (2300, -420, 950), 14)
    s.cam('Shot_D3_Head', (200, -3600, 1900), dm.head_world(3, (60, 0, 0)), 20)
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


main()
