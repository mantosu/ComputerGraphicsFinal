"""Build L_SiofraAncestorRoad and L_SiofraAncestorGate: the way to the Ancestor Spirit. Run inside Unreal Editor 5.6.

Road   a paved road between columns under a violet sky, and at its end the skull with antlers that burns blue (0 to 9 s of the recording)
Gate   a cave whose narrow place is filled with golden mist (12 to 18 s of it)
Both after Saved/DeerRef/siofra_open_wide.png. Needs cg_mesh.py, make_slice_meshes.py and the materials of build_slice.py; the tools are those of build_ancestor.py.
"""
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import ancestor_cue as cue  # noqa: E402
import build_ancestor as k  # noqa: E402

b, s, t, mm, V, rot, actors = k.b, k.s, k.t, k.mm, k.V, k.rot, k.actors
node, custom, out, finish, sample = k.node, k.custom, k.out, k.finish, k.sample
noise = s.g.noise
FPS = cue.FPS
VIOLET = (.050, .046, .165)
GOLD = (1., .58, .17)


def smooth(a, z, x):
    u = min(1., max(0., (x - a) / (z - a)))
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- materials of the road
def night():
    """The sky of the river, more violet and lighter towards the edge of the world, as over the road in the game."""
    m = b.new_material('M_RoadSky', unlit=True, two_sided=True)
    out(custom(m, k.NOISE + """
float3 d=-normalize(V);
float up=saturate(d.z);
float w=f.fbm(d*5.);
float cloud=smoothstep(.40,.80,f.fbm(d*3.1+w*.9+.55*(f.fbm(d*11.+2.)-.5)));
cloud*=smoothstep(.04,.17,length(d-float3(.837,.385,.387)));  // a round cloud stood there and looked like a mistake
float veil_=smoothstep(.35,.75,f.fbm(float3(d.xy*5.,d.z*2.4)+w*.7+4.));
float3 col=lerp(float3(.092,.082,.300),float3(.010,.012,.050),smoothstep(-.02,.52,up));
col+=cloud*lerp(float3(.085,.050,.27),float3(.03,.13,.30),smoothstep(.35,.65,f.fbm(d*4.+3.)))*lerp(.30,.85,up);
col*=lerp(.72,1.25,veil_);
for(int i=0;i<4;i++){
  float s_=70.+i*66.;
  float3 p=d*s_,c=floor(p);
  float3 o=float3(f.h(c+.13),f.h(c+17.3),f.h(c+31.7))*.6+.2;
  float keep=step(.900,f.h(c+53.1));
  float r=length(frac(p)-o)/s_*1150.;
  col+=keep*exp(-r*r*1.6)*lerp(float3(.55,.7,1.),float3(1.,.88,.80),f.h(c+71.9))*(.10+3.8*pow(f.h(c+97.3),10.));
}
return col;""", {'V': node(m, 'CameraVectorWS')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def skull_bone():
    """Bone and antler in one: uv is (light, groove), and light is below zero on the skull. Black antlers; light seeps out of the skull."""
    m = b.new_material('M_SkullHorns', two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'O': node(m, 'ObjectPositionWS'), 'T': node(m, 'Time'), 'Lit': k.now(m, 'Lit')}
    code = k.NOISE + 'float3 q=P-O; float bone=step(U.x,-.5), dent=saturate(U.y);\n'
    out(custom(m, code + """
float age=f.fbm(q*.07), fine=f.fbm(q*.31);
float3 horn=lerp(float3(.006,.008,.009),float3(.030,.036,.036),smoothstep(.35,.7,age*.5+fine*.5))*(1.-.8*dent);
float3 skull=lerp(float3(.09,.10,.085),float3(.36,.37,.31),smoothstep(.3,.7,age*.4+fine*.6))*(1.-.6*dent);
return lerp(horn,skull,bone);""", pins), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.7), 'MP_ROUGHNESS')
    out(custom(m, code + """
float vein=smoothstep(.53,.66,f.fbm(q*.10+float3(0,0,-T*.12)));
float up=smoothstep(.72,1.,U.x);
float e=lerp(up*up*.45*f.fbm(q*.2+T*.2)+.25*vein*smoothstep(.0,.35,.35-U.x),.02+.24*vein*(1.-.6*dent),bone);
return float3(.10,.72,.86)*e*(.7+3.*Lit);""", pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


SKULL_FIRE = (460., 520., 520.)
BLUE = """
float z=q.z/box.z*.5+.5, side=length(q.xy*float2(1.,.82))/box.x;
float3 p=float3(q.xy/40.,q.z/84.); p.z-=T*1.15;
float n=f.fbm(p+f.n(p*.55+float3(0,0,T*.4))*1.3);
float body=smoothstep(.98,.10,side+.55*z)*smoothstep(0.,.16,z)*smoothstep(1.,.45,z);
k=saturate((n-.47+.15*body+.12*Lit)*5.2)*body*(1.1+1.4*Lit);
c=lerp(float3(.006,.120,.170),float3(.13,.52,.58),saturate(k*1.25-.25))*(.9+2.9*Lit*Lit);
"""


def road_materials():
    stone = s.tex('marble_rock_01_Diffuse')
    m = k.common_materials()
    m['Stone'] = ue.load_asset(k.SLICE_MATS + 'MI_Stone')
    m['Flag'] = s.instance('MI_RoadFlag', ue.load_asset(k.SLICE_MATS + 'M_Surface_MASKS'), {
        'Diffuse': stone, 'Normal': s.tex('marble_rock_01_nor_dx'), 'Rough': s.tex('marble_rock_01_Rough')},
        dict(Tiling=.36, Desat=.6, Moss=.42, Bright=.80), (.86, .88, 1.))
    m.update(Sky=night(), Skull=skull_bone(), Fire=k.veil('M_SkullFire', SKULL_FIRE, BLUE, 150., .25), Mote=ue.load_asset(k.SLICE_MATS + 'M_Mote'))
    return m


# ---------------------------------------------------------------- the road
SKULL_X = 3080.


def rise(x):
    return 90 + 130 * smooth(600, 3100, x)


def ground(x, y):
    """As in cg_mesh.py, without its small bumps."""
    d = max(abs(y) - 560, 0)
    return rise(x) - 9 + 34 * smooth(0, 260, d) + 30 * smooth(300, 1500, d)


def pave():
    """Big slabs in rows across the road, worn and a little out of level; some are gone and grass stands there."""
    stones, holes = {'SM_PavingA': [], 'SM_PavingB': []}, []
    x = -1560.
    while x < 3560:
        scale = k.R(.82, 1.06)
        deep, y = 330 * scale, -560 + k.R(-150, 60)
        while y < 600:
            name = 'SM_PavingB' if k.rng.random() < .35 else 'SM_PavingA'
            size = scale if name == 'SM_PavingA' else scale * 1.1
            wide = (420 if name == 'SM_PavingA' else 330) * size
            cx, cy = x + deep / 2 + k.R(-3, 3), y + wide / 2
            y += wide + 3
            edge = abs(cy) > 330
            if abs(cx - SKULL_X) > 500 and k.rng.random() < (.17 if edge else .035):
                holes.append((cx, cy))
                continue
            slope = math.degrees(math.atan((rise(cx + 60) - rise(cx - 60)) / 120))
            sink = k.R(-4, 3) - (k.R(0, 9) if edge else 0)
            way = 1 if k.rng.random() < .5 else -1  # which of its ends points down the road
            stones[name].append(s.transform(s.G[name], cx, cy, rise(cx) - 42 * size + sink, rot(way * slope + k.R(-.7, .7), k.R(-.7, .7), 90 * way + k.R(-1.3, 1.3)), size))
        x += deep + 3
    for name, rows in stones.items():
        s.scatter(s.G[name], 'Flag', 'Road', rows)
    return holes


def columns():
    whole, broken = ('SM_ColumnA', 'SM_ColumnB'), ('SM_ColumnBrokenA', 'SM_ColumnBrokenB')
    spots = [(150 + 900 * i + k.R(-40, 40), side * (850 + k.R(-20, 20)), (side, i) in ((-1, 2), (1, 3), (-1, 4)), .84) for side in (-1, 1) for i in range(-1, 4)]
    spots += [(-300 + 1150 * i + k.R(-200, 200), side * k.R(1750, 1950), k.rng.random() < .4, .84) for side in (-1, 1) for i in range(4)]
    spots += [(k.R(-300, 3300), side * k.R(2600, 3100), k.rng.random() < .4, .9) for side in (-1, 1) for _ in range(4)]
    for x, y, gone, size in spots:
        z = ground(x, y)
        s.place(s.G['SM_Plinth'], 'Stone', 'Road', x, y, z - 26, rot(k.R(-1, 1), k.R(-1, 1), k.R(-4, 4)), .98)
        s.place(s.G[k.rng.choice(broken if gone else whole)], 'Stone', 'Road', x, y, z + 36, rot(k.R(-1.2, 1.2), k.R(-1.2, 1.2), k.R(0, 360)), size)
    for x, y, yaw, size in ((1120, -560, 78, .62), (2180, 700, 24, .55), (1900, -980, 120, .7)):
        a = s.place(s.G['SM_Drum'], 'Stone', 'Road', x, y, ground(x, y) + 80, rot(0, 0, yaw), size, 'FallenDrum')
        a.set_actor_rotation(rot(90 + k.R(-3, 3), 0, yaw), False)
    s.place(s.G['SM_Lintel'], 'Stone', 'Road', 1500, 900, ground(1500, 900) - 60, rot(6, -7, 64), .62, 'FallenLintel')
    for _ in range(60):
        x, side = k.R(-600, 3300), k.rng.choice((-1, 1))
        y = side * (560 + 900 * k.rng.random() ** 1.6)
        name = k.rng.choice(('SM_BlockA', 'SM_BlockB', 'SM_BlockB', 'SM_BlockC', 'SM_BlockC', 'SM_AshlarB'))
        s.place(s.G[name], 'Stone', 'Road', x, y, ground(x, y) - k.R(6, 26), rot(k.R(-20, 20), k.R(-20, 20), k.R(0, 360)), k.R(.6, 1.2))


def road_plants(holes):
    blades = {m: [] for m in s.S['grass_bermuda_01'] if not any(w in m.get_name() for w in ('dead', 'seedling', 'single'))}
    ferns, keys = {m: [] for m in s.S['fern_02']}, list(blades)

    def tuft(x, y, lo, hi):
        m = k.rng.choice(keys)
        blades[m].append(s.transform(m, x, y, ground(x, y) - 2, rot(k.R(-14, 14), k.R(-14, 14), k.R(0, 360)), k.R(lo, hi)))
    for _ in range(52000):
        x, y = k.R(-900, 3650), k.R(-2300, 2300)
        d = abs(y) - 540
        if d > 0 and noise(x / 190., y / 190., 33) + .5 * noise(x / 60., y / 60., 34) > .22 - .30 * smooth(300, 0, d):
            tuft(x, y, 1.8, 4.6)
    for x, y in holes:
        for _ in range(420):
            tuft(x + k.R(-160, 160), y + k.R(-205, 205), 1.7, 4.2)
    for _ in range(9000):  # in the joints
        x, y = k.R(-700, 3500), k.R(-560, 560)
        if noise(x / 120., y / 120., 41) > .12:
            tuft(x, y, 1.2, 2.6)
    for _ in range(420):
        x, side = k.R(-600, 3500), k.rng.choice((-1, 1))
        y = side * (600 + 1300 * k.rng.random() ** 1.4)
        if noise(x / 260., y / 260., 8) > -.05:
            m = k.rng.choice(list(ferns))
            ferns[m].append(s.transform(m, x, y, ground(x, y) - 3, rot(k.R(-9, 9), k.R(-9, 9), k.R(0, 360)), k.R(.7, 1.7)))
    for kind, mat in ((blades, 'Grass'), (ferns, 'Fern')):
        for mesh, rows in kind.items():
            if rows:
                s.scatter(mesh, mat, 'Plants', rows)


def skull():
    z = rise(SKULL_X)
    s.place(s.G['SM_Plinth'], 'Stone', 'Skull', SKULL_X, 0, z - 30, rot(.6, -.5, 4), 1.05, 'SkullStep')
    s.place(s.G['SM_Lintel'], 'Stone', 'Skull', SKULL_X + 15, 0, z + 34, rot(0, 0, 92), .20, 'SkullStone')
    top = z + 34 + 240 * .20
    a = b.register(actors.spawn_actor_from_class(ue.StaticMeshActor, V(SKULL_X + 20, 0, top - 4), rot(0, 0, 0)), 'SkullHorns', 'Skull')
    a.static_mesh_component.set_static_mesh(s.G['SM_SkullHorns'])
    a.static_mesh_component.set_material(0, s.M['Skull'])
    f = b.put('Cube', 'Fire', 'Skull', (SKULL_X + 105, 0, top + SKULL_FIRE[2] / 2 - 60), SKULL_FIRE, label='SkullFire', shadow=False)  # behind the face
    f.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    k.lamp('SkullLight', 'Skull', (SKULL_X - 210, -120, top + 150), 14., k.GLOW, 2200, 40, 'LitLow')
    k.lamp('SkullLightBack', 'Skull', (SKULL_X + 130, 40, top + 190), 70., k.GLOW, 2600, 60, 'LitLow')
    dots = []
    for _ in range(150):
        r, at, h = 40 + 420 * k.rng.random(), k.R(0, 2 * math.pi), 620 * k.rng.random() ** 1.3
        size = k.R(.008, .022)
        dots.append(ue.Transform(V(SKULL_X + r * math.cos(at), r * math.sin(at), top + h), rot(), V(size, size, size)))
    s.scatter(b.SHAPES['Sphere'], 'Mote', 'Skull', dots, shadow=False)


def low_glow():
    """The lamps of the skull: they burn from the beginning, and flare with Lit."""
    m = b.new_material('M_LitLow')
    m.set_editor_property('material_domain', ue.MaterialDomain.MD_LIGHT_FUNCTION)
    out(custom(m, 'return ((.22+.78*Lit)*(.84+.10*sin(T*6.3+sin(T*3.1)*2.)+.06*sin(T*15.+sin(T*6.)*3.))).xxx;', {'T': node(m, 'Time'), 'Lit': k.now(m, 'Lit')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def light(key, ambient, fog, grade, pitch=-40., yaw=0.):
    """The lamps every level has, set for this one. key: (intensity, colour); fog: (density, falloff, colour)."""
    b.build_light()
    named = {a.get_actor_label(): a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG)}
    named['CeilingGlow'].set_actor_rotation(rot(0, pitch, yaw), False)
    c = named['CeilingGlow'].get_component_by_class(ue.DirectionalLightComponent)
    c.set_intensity(key[0])
    c.set_light_color(ue.LinearColor(*key[1], 1))
    c.set_editor_property('light_source_angle', 3.)
    named['StarAmbient'].set_actor_location(V(0, 0, 500), False, False)
    named['StarAmbient'].light_component.set_intensity(ambient)
    q = named['Grade'].get_editor_property('settings')
    for name, v in dict(color_saturation=ue.Vector4(1.05, 1.05, 1.05, 1), color_contrast=ue.Vector4(1.12, 1.12, 1.12, 1), auto_exposure_bias=grade, bloom_intensity=1.).items():
        q.set_editor_property('override_' + name, True)
        q.set_editor_property(name, v)
    named['Grade'].set_editor_property('settings', q)
    c = named['CaveMist'].component
    c.set_volumetric_fog(False)
    c.set_fog_density(fog[0])
    c.set_fog_height_falloff(fog[1])
    c.set_fog_max_opacity(1.)
    c.set_editor_property('fog_cutoff_distance', 9000.)
    c.set_editor_property('fog_inscattering_luminance', ue.LinearColor(*fog[2], 1))


def ceiling(size):
    c = b.put('Sphere', 'Sky', 'Sky', (1000, 0, 0), (size, size, size), label='Ceiling', shadow=False).static_mesh_component
    c.set_editor_property('affect_dynamic_indirect_lighting', False)
    c.set_editor_property('affect_distance_field_lighting', False)
    c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)


def shell(name, mat, folder):
    a = b.register(actors.spawn_actor_from_class(ue.StaticMeshActor, V()), name, folder)
    a.static_mesh_component.set_static_mesh(s.G[name])
    a.static_mesh_component.set_material(0, s.M[mat])


def road():
    s.G, s.S = s.import_generated(), s.load_scans()
    b.M = s.M = dict(road_materials(), LitLow=low_glow())
    shell('SM_Way', 'Mud', 'Road')
    ceiling(60000)
    holes = pave()
    columns()
    road_plants(holes)
    skull()
    light((2.2, (.62, .68, 1.)), 3.4, (.010, .25, VIOLET), 1.35, -38., 208.)

    cut = cue.frames('AncestorRoad')
    flare = cut['Flare'][0] / FPS
    q, cuts = k.open_film('AncestorRoad', lambda sec: .10 * smooth(cut['Skull'][0] / FPS + 2.5, flare, sec) + .90 * smooth(flare + .3, flare + 2.8, sec) ** 1.6)
    ends = cue.VISITOR['Skull'][1][0]
    # Along the road behind the visitor, who is small under the columns
    lo, hi = cut['Road']
    k.visitor(q, 'Road', lo, hi, lambda x, y: rise(x))
    k.camera(q, cuts, 'Cine_Road', 26., lo, hi, k.glide(lo, hi, ((-330., -60., rise(0) + 78.), (1500., 15., 385.)), ((60., -45., rise(0) + 92.), (1900., 15., 385.)), .3))
    # The last steps up to it
    lo, hi = cut['Skull']
    k.visitor(q, 'Skull', lo, hi, lambda x, y: rise(x))
    k.camera(q, cuts, 'Cine_Skull', 30., lo, hi, k.glide(lo, hi, ((ends - 800, -70., rise(ends - 700) + 118.), (SKULL_X, 25., rise(SKULL_X) + 215.)), ((ends - 470, -66., rise(ends - 400) + 138.), (SKULL_X, 28., rise(SKULL_X) + 225.)), .7))
    # It looks back
    lo, hi = cut['Flare']
    k.camera(q, cuts, 'Cine_Flare', 35., lo, hi, k.glide(lo, hi, ((SKULL_X - 660, -120., rise(SKULL_X) + 130.), (SKULL_X, 6., rise(SKULL_X) + 226.)), ((SKULL_X - 430, -70., rise(SKULL_X) + 128.), (SKULL_X, 4., rise(SKULL_X) + 186.)), .3))
    b.assets.save_loaded_asset(q, False)


# ---------------------------------------------------------------- the gate
MIST_BOX = (1000., 1350., 1250.)
GOLDEN = """
float z=q.z/box.z*.5+.5;
float3 p=float3(q.xy,q.z*.52)/215.; p.z-=T*.24;
float w=f.fbm(p*.9+float3(0,0,T*.06));
float n=f.fbm(p*1.5+w*2.1);
float tongue=smoothstep(.44,.72,n+.10*smoothstep(.22,.0,z));  // brightest where it licks over the floor
k=(.62+1.2*tongue)*smoothstep(1.,.45,abs(q.x)/box.x)*smoothstep(1.,.62,abs(q.y)/box.y+.18*w);  // no straight sides
c=lerp(float3(.0075,.0115,.0055),float3(.235,.112,.017),tongue*tongue)*lerp(1.25,.40,z);
"""


def golden_wall():
    """What stands behind the mist, so that neither the lens nor the wet floor sees the open sky through it."""
    m = b.new_material('M_GoldenWall', unlit=True)
    out(custom(m, k.NOISE + """
float3 q=P/230.; q.z=q.z*.5-T*.22;
float n=f.fbm(q+f.fbm(q*.8)*1.8), z=saturate(P.z/1200.);
return lerp(float3(.010,.013,.006),float3(.215,.105,.018),pow(smoothstep(.40,.72,n+.10*smoothstep(.22,0.,z)),1.6))*lerp(1.2,.45,z);""", {'P': node(m, 'WorldPosition'), 'T': node(m, 'Time')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def gate_materials():
    m = dict(k.common_materials(), Wall=golden_wall(), Mud=k.ground('M_GateGround', 0.))  # a mirror would show the straight sides of the gate
    m.update(Sky=k.sky(), Rock=s.cleft_material('M_GateRock', (3.4, 1.5), gain=.62, streaks=.55, mossy=.1, tint=(.86, .95, .92)),
             Mist=k.veil('M_GoldenMist', MIST_BOX, GOLDEN, 210., .97, 44), Flicker=ue.load_asset(k.SLICE_MATS + 'M_FireFlicker'))
    return m


def cave_size(x):
    """Half width and height of the cave at x, as in cg_mesh.py."""
    near, far = smooth(300, 1440, x), smooth(1620, 2800, x)
    return 1500 - 1070 * near + 700 * far, 1250 - 330 * near + 500 * far


def gate():
    s.G, s.S = s.import_generated(), s.load_scans()
    b.M = s.M = gate_materials()
    for name in ('SM_MarshFar', 'SM_MarshNear'):
        shell(name, 'Mud', 'Cave')
    shell('SM_GateCave', 'Rock', 'Cave')
    ceiling(52000)
    # What hangs round the gate and from the roof of the hall
    for n in range(64):
        by_gate = n < 34
        x = k.R(1120, 1560) if by_gate else k.R(-400, 1100)
        half, high = cave_size(x)
        u = k.R(-.92, .92)
        y = u * half
        root = high * (1 - abs(u) ** 2.6) ** .5 + 190  # well inside the roof: it is not as even as this curve
        long = k.R(160, 560) * (1.1 if by_gate else .7) + 200
        name = k.rng.choice(('SM_ToothA', 'SM_ToothB', 'SM_ToothC'))
        s.place(s.G[name], 'Rock', 'Cave', x, y, root, rot(180 + k.R(-3, 3), k.R(-3, 3), k.R(0, 360)), long / s.G[name].get_bounding_box().max.z, 'Tooth')
    for _ in range(26):  # and what has grown up under it
        x, side = k.R(300, 1500), k.rng.choice((-1, 1))
        y = side * cave_size(x)[0] * k.R(.62, .90)
        name = k.rng.choice(('SM_ToothA', 'SM_ToothB', 'SM_ToothC'))
        s.place(s.G[name], 'Rock', 'Cave', x, y, mm.bed(x, y) - 12, rot(k.R(-3, 3), k.R(-3, 3), k.R(0, 360)), k.R(60, 260) / s.G[name].get_bounding_box().max.z, 'Stump')
    x = 1640.
    f = b.put('Cube', 'Mist', 'Gate', (x, 0, MIST_BOX[2] / 2 - 25), MIST_BOX, label='GoldenMist', shadow=False)
    f.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    b.put('Cube', 'Wall', 'Gate', (2230, 0, 750), (20, 3400, 2000), label='GoldenWall', shadow=False)
    for px, py, pz, power in ((1290, -160, 560, 11.), (1270, 170, 640, 11.), (2050, 60, 300, 20.)):
        k.lamp('MistLight', 'Gate', (px, py, pz), power, GOLD, 1700, 90, 'Flicker', 0.)
    k.lamp('HallLight', 'Gate', (-250, 250, 900), 30., (.20, .75, .80), 3400, 200, None, 0.)
    light((0., (.5, .9, .9)), 3., (.60, .25, (.0110, .0480, .0500)), 1.4)

    cut = cue.frames('AncestorGate')
    q, cuts = k.open_film('AncestorGate', lambda sec: 0.)

    def floor(x, y):
        return mm.bed(x, y)
    lo, hi = cut['Gate']
    k.visitor(q, 'Gate', lo, hi, floor)
    k.camera(q, cuts, 'Cine_Gate', 28., lo, hi, k.glide(lo, hi, ((-430., 60., 128.), (1500., 0., 395.)), ((40., 48., 146.), (1700., 0., 385.)), .4))
    lo, hi = cut['Through']
    k.visitor(q, 'Through', lo, hi, floor)
    k.camera(q, cuts, 'Cine_Through', 30., lo, hi, k.glide(lo, hi, ((860., 60., 150.), (1700., 0., 200.)), ((1330., 40., 158.), (2100., 0., 205.)), .2))
    b.assets.save_loaded_asset(q, False)


if __name__ == '__main__':
    for level, make in (('AncestorRoad', road), ('AncestorGate', gate)):
        k.rng = s.rng = random.Random(31)
        k.R = s.R = k.rng.uniform
        k.film(level, make)
    ue.log('SIOFRA road and gate saved')
