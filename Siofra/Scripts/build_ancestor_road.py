"""Build L_SiofraAncestorRoad and L_SiofraAncestorGate: the way to the Ancestor Spirit. Run inside Unreal Editor 5.6.

Road   the square behind the blue gate and the stairs (build_court.py), and above them a paved road between columns under a violet sky; at its end lie the
       remains of an Ancestor Spirit, black antlers and a blue fire (0 to 9 s of the recording, and Saved/DeerRef/er_antlers.png)
Gate   a cave whose narrow place is filled with golden mist (12 to 18 s of it)
Both after Saved/DeerRef/siofra_open_wide.png. Needs cg_mesh.py, court_mesh.py, make_slice_meshes.py and the materials of build_slice.py; the tools are those
of build_ancestor.py.
"""
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import ancestor_cue as cue  # noqa: E402
import build_ancestor as k  # noqa: E402
import build_court as court  # noqa: E402
import build_fire  # noqa: E402
import build_gate  # noqa: E402
import cleft_mesh as cleft  # noqa: E402
import way_shape as ws  # noqa: E402

b, s, t, mm, V, rot, actors = k.b, k.s, k.t, k.mm, k.V, k.rot, k.actors
node, custom, out, finish, sample = k.node, k.custom, k.out, k.finish, k.sample
noise, smooth, rise, ground, SKULL_X = s.g.noise, ws.smooth, ws.rise, court.ground, ws.SKULL_X
FPS = cue.FPS
VIOLET = (.050, .046, .165)
GOLD = (1., .58, .17)


# ---------------------------------------------------------------- materials of the road
def night():
    """The sky of the river, more violet and lighter towards the edge of the world, as over the road in the game."""
    m = b.new_material('M_RoadSky', unlit=True, two_sided=True)
    out(custom(m, s.ROAD_SKY, {'V': node(m, 'CameraVectorWS')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def road_materials():
    stone = s.tex('marble_rock_01_Diffuse')
    m = k.common_materials()
    m['Stone'] = ue.load_asset(k.SLICE_MATS + 'MI_Stone')
    m['Flag'] = s.instance('MI_RoadFlag', ue.load_asset(k.SLICE_MATS + 'M_Surface_MASKS'), {
        'Diffuse': stone, 'Normal': s.tex('marble_rock_01_nor_dx'), 'Rough': s.tex('marble_rock_01_Rough')},
        dict(Tiling=.36, Desat=.6, Moss=.42, Bright=.60), (.88, .88, .97))
    m.update(court.materials(), Sky=night(), Fire=build_fire.blue(lambda m: k.now(m, 'Lit')))
    for name, asset in dict(Mote='M_Mote', CleftRock='M_CleftRock', FarRock='M_FarRock', Water='M_RiverWater', rock_moss_set_02='MI_rock_moss_set_02').items():
        m[name] = ue.load_asset(k.SLICE_MATS + asset)
    missing = [name for name, asset in m.items() if not asset]
    if missing:
        raise RuntimeError('missing materials: %s' % missing)
    return m


def mountains():
    """They stand round square and road and leave them open to the water behind the remains. The levels of the bank and of the road are shown together,
    this one at ROAD_AT; so what is given in the river's coordinates is moved back by that."""
    x0, y0, z0 = cleft.ROAD_AT
    for name, sunk in (('SM_CleftR2', 0), ('SM_CleftL2', 0), ('SM_CleftRidge', 750)):  # behind the remains there is mostly sky
        a = shell(name, 'CleftRock', 'Mountains')
        a.set_actor_location(V(-x0, -y0, -z0 - sunk), False, False)
        a.static_mesh_component.set_cast_shadow(False)  # else the road lay in their shade
    fallen = {m: [] for m in s.S['rock_moss_set_01']}
    for side in 'RL':
        begins = cleft.opens(side) + 60
        for x, y, nx, ny, past in cleft.outline(side, 130):
            if past < begins or x - x0 > 4700:
                continue
            for _ in range(3):
                d = 30 + 760 * k.rng.random() ** 2.4
                px, py, size = x - x0 + nx * d + k.R(-80, 80), y - y0 + ny * d + k.R(-80, 80), (.30 + 2.1 * k.rng.random() ** 2.2) * (1 - .6 * d / 800)
                if abs(py) < (800 if px > ws.WALL_X else 560):
                    continue
                m = k.rng.choice(list(fallen))
                fallen[m].append(s.transform(m, px, py, max(ground(px, py), ws.WATER - 90) - 60 * size, rot(k.R(-25, 25), k.R(-25, 25), k.R(0, 360)), size))
    for m, rows in fallen.items():
        s.scatter(m, 'rock_moss_set_01', 'Mountains', rows)


# ---------------------------------------------------------------- the road
def pave():
    """Big slabs in rows across the road, worn and a little out of level; some are gone and grass stands there. They begin at the last step of the stairs."""
    stones, holes = {'SM_PavingA': [], 'SM_PavingB': []}, []
    x = ws.TOP + 18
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
            if cx > -1200 and abs(cx - SKULL_X) > 500 and k.rng.random() < (.17 if edge else .035):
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
    spots += [(k.R(-300, 3300), k.R(2500, 2900) if side > 0 else -k.R(2100, 2300), k.rng.random() < .4, .9) for side in (-1, 1) for _ in range(4)]  # on the left the ground ends there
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
    for dx, y, wide, much in ((-250, -270, 75, 260), (-90, -330, 95, 420), (120, -300, 80, 260), (-60, 330, 85, 300), (190, 260, 110, 420), (300, -120, 90, 240), (330, 420, 120, 380), (-420, 300, 60, 150)):
        for _ in range(much):  # high tufts round the remains, as in er_antlers.png
            tuft(SKULL_X + dx + k.rng.gauss(0, wide), y + k.rng.gauss(0, wide * .5), 2.4, 6.4)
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
    """They lie on the bare slabs, the head on its chin, and behind it the bones of the body burn blue."""
    z = rise(SKULL_X)
    court.stand('SM_HornRemains', 'Remains', 'Skull', (SKULL_X, 0, z), label='HornRemains')
    court.unseen('Remains', (SKULL_X + 130, 0, z + 100), (340, 330, 220))
    build_fire.stand('SkullFire', 'Fire', 'Skull', (SKULL_X + 150, 0, z - 6), build_fire.BLUE_BOX)
    for x, y, h, power, reach in ((-190, -150, 170, 7., 1800), (250, 60, 260, 60., 2600), (30, -150, 70, 16., 1300), (40, 160, 70, 16., 1300)):  # behind the black of the antlers it is bright
        k.lamp('SkullLight', 'Skull', (SKULL_X + x, y, z + h), power, k.GLOW, reach, 45, 'LitLow')
    k.lamp('HandLight', 'Skull', (SKULL_X + 5, 85, z + 200), 5., (.80, .88, 1.), 520, 25, 'LitLow')  # else hand and antlers are one black
    dots = []
    for n in range(210):
        r, at, h = 40 + (180 if n < 130 else 460) * k.rng.random(), k.R(0, 2 * math.pi), (330 if n < 130 else 640) * k.rng.random() ** 1.2
        size = k.R(.007, .019)
        dots.append(ue.Transform(V(SKULL_X + 90 + r * math.cos(at), r * math.sin(at), z + 12 + h), rot(), V(size, size, size)))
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
    c.set_editor_property('forward_shading_priority', 1)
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
    return a


def road():
    s.G, s.S = s.import_generated(), s.load_scans()
    b.M = s.M = dict(road_materials(), LitLow=low_glow())
    shell('SM_Way', 'Mud', 'Road')
    mountains()
    ceiling(100000)
    court.build()
    holes = pave()
    columns()
    road_plants(holes)
    skull()
    light((2.2, (.62, .68, 1.)), 3.4, (.010, .25, VIOLET), 1.35, -38., 208.)
    s.fill((.46, .50, 1.), .8, -24, 20)
    b.put('Plane', 'Water', 'Sky', (9000, 0, ws.WATER), (60000, 60000, 100), label='WaterBehind', shadow=False)
    for a in actors.get_all_level_actors():  # shown together with the bank, this level leaves sky, air, lamps and water to the other one
        if a.actor_has_tag(b.TAG) and str(a.get_folder_path()) in ('Siofra/Lighting', 'Siofra/Sky'):
            a.tags = [ue.Name(b.TAG), ue.Name('OnlyAlone')]
    touch()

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
    k.camera(q, cuts, 'Cine_Skull', 30., lo, hi, k.glide(lo, hi, ((ends - 800, -70., rise(ends - 700) + 118.), (SKULL_X, 25., rise(SKULL_X) + 135.)), ((ends - 470, -66., rise(ends - 400) + 138.), (SKULL_X, 28., rise(SKULL_X) + 130.)), .7))
    # It looks back
    lo, hi = cut['Flare']
    k.camera(q, cuts, 'Cine_Flare', 35., lo, hi, k.glide(lo, hi, ((SKULL_X - 660, -120., rise(SKULL_X) + 130.), (SKULL_X, 6., rise(SKULL_X) + 135.)), ((SKULL_X - 430, -70., rise(SKULL_X) + 128.), (SKULL_X, 4., rise(SKULL_X) + 112.)), .3))
    b.assets.save_loaded_asset(q, False)


# ---------------------------------------------------------------- the hand on the antlers
TOUCH = dict(Reach=(0, 90), Hand=(90, 165), Blaze=(165, 240))  # frames; SiofraJourney.cpp and touch() in journey_sound.py know them too
STANDS = (SKULL_X - 60, -46.)  # before the head, between the antlers; reach_rig.py has it too, for there the arm is made to fit


def touch():
    """What one sees after pressing E: a hand comes out of the cloak and closes round the first of the spikes behind the head (Ma in court_mesh.py), and
    everything burns up. The picture goes white at the end. How arm and fingers move is in the clip of reach_rig.py, which begins with the shot of the hand."""
    whole, t.END = t.END, TOUCH['Blaze'][1]
    q, cuts = k.open_film('SkullTouch', lambda sec: .10 + .24 * smooth(4.1, 5.5, sec) + .66 * smooth(5.4, 7.8, sec) ** 1.5)
    s.M['Glove'] = k.leather()
    top = rise(SKULL_X)
    cue.VISITOR.update({n: (STANDS, STANDS, (0., 1.)) for n in ('Reach', 'Blaze')})
    k.visitor(q, 'Reach', *TOUCH['Reach'], lambda x, y: top + 1., STANDS)
    k.visitor(q, 'Blaze', TOUCH['Hand'][0], TOUCH['Blaze'][1], lambda x, y: top + 1., STANDS, True)
    # First the picture of er_antlers.png, over their shoulder; then the hand, from where the fire is; then low from the side, when it blazes
    lo, hi = TOUCH['Reach']
    k.camera(q, cuts, 'Cine_Reach', 27., lo, hi, k.glide(lo, hi, ((SKULL_X - 430, 8., top + 172.), (SKULL_X, -2., top + 112.)), ((SKULL_X - 350, 2., top + 166.), (SKULL_X, -4., top + 112.)), .5))
    lo, hi = TOUCH['Hand']
    k.camera(q, cuts, 'Cine_Hand', 46., lo, hi, k.glide(lo, hi, ((SKULL_X + 36, 38., top + 150.), (SKULL_X - 18, -32., top + 119.)), ((SKULL_X + 24, 24., top + 143.), (SKULL_X - 15, -31., top + 118.)), .5))
    lo, hi = TOUCH['Blaze']
    k.camera(q, cuts, 'Cine_Blaze', 26., lo, hi, k.glide(lo, hi, ((SKULL_X - 390, 215., top + 70.), (SKULL_X - 10, -15., top + 112.)), ((SKULL_X - 325, 185., top + 70.), (SKULL_X - 10, -15., top + 118.)), .3))
    b.assets.save_loaded_asset(q, False)
    t.END = whole


# ---------------------------------------------------------------- the gate
MIST_BOX = (900., 1500., 1250.)
GATE_X = 1480.  # where the curtain of flowstone stands; SiofraJourney.cpp knows it too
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
    m = dict(k.common_materials(), Wall=golden_wall(), Mud=k.ground('M_GateGround', 0., 2.3))  # a mirror would show the straight sides of the gate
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
        x = k.R(960, 1290) if by_gate else k.R(-1500, 1000)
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
    build_gate.golden(s.G, s.M['Rock'], GATE_X, s.M['Flicker'])
    f = b.put('Cube', 'Mist', 'Gate', (GATE_X + 90 + MIST_BOX[0] / 2, 0, MIST_BOX[2] / 2 - 25), MIST_BOX, label='GoldenMist', shadow=False)  # what one walks into behind it
    f.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    b.put('Cube', 'Wall', 'Gate', (2400, 0, 750), (20, 3400, 2000), label='GoldenWall', shadow=False)
    k.lamp('MistLight', 'Gate', (2050, 60, 300), 20., GOLD, 1700, 90, 'Flicker', 0.)
    # The hall is closed on all sides, so no sky lights it: its own green dusk does
    for px, py, pz, power in ((-250, 250, 900, 44.), (-1250, -350, 700, 30.), (450, -520, 620, 26.), (-500, 850, 420, 16.), (-600, -900, 420, 16.)):
        k.lamp('HallLight', 'Gate', (px, py, pz), power * 1.6, (.20, .75, .80), 3400, 200, None, 0.)
    light((0., (.5, .9, .9)), 3., (.60, .25, (.0110, .0480, .0500)), 1.4)
    s.fill((.30, .85, .86), .90, -38, 25)
    s.fill((.34, .72, .95), .40, 20, 200)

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
