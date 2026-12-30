"""What one comes to behind the blue gate, after Saved/DeerRef/er_plaza.png and er_stairs.png: a square half under water with one fire at its far bank, trunks as
thick as towers on the left, a cliff on the right, the stairs between burning pillars, and the great wall with its gateway. Used by build_ancestor_road.py
inside Unreal Editor 5.6. The meshes are those of court_mesh.py; where everything lies is said in way_shape.py.
"""
import array
import math

import unreal as ue

import build_ancestor as k
import way_shape as ws

b, s, V, rot, actors = k.b, k.s, k.V, k.rot, k.actors
node, custom, out, finish = k.node, k.custom, k.out, k.finish
noise, smooth = s.g.noise, ws.smooth
FIRE = (-4330., -1060.)  # the pillar at the bank


# ---------------------------------------------------------------- the ground, as cg_mesh.py has made it
class Ground:
    def __init__(self):
        rows = array.array('f')
        with open(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets/generated/way_heights.bin', 'rb') as f:
            rows.frombytes(f.read())
        self.x0, self.y0, self.dx, self.dy = rows[:4]
        self.n, self.m, self.z = int(rows[4]), int(rows[5]), rows[6:]

    def __call__(self, x, y):
        u, v = (x - self.x0) / self.dx, (y - self.y0) / self.dy
        i, j = min(max(int(u), 0), self.n - 2), min(max(int(v), 0), self.m - 2)
        u, v, k_ = min(max(u - i, 0.), 1.), min(max(v - j, 0.), 1.), i * self.m + j
        z = self.z
        return (z[k_] * (1 - v) + z[k_ + 1] * v) * (1 - u) + (z[k_ + self.m] * (1 - v) + z[k_ + self.m + 1] * v) * u


ground = Ground()


# ---------------------------------------------------------------- materials
def pillar_stone():
    """The fire on its top cannot light its sides, for it stands above them: so they glow a little by themselves, most on what looks up. uv.y: metres above its foot."""
    m = s.cleft_material('M_FirePillar', (1.9, .8), gain=.62, streaks=.35, mossy=.12, tint=(.96, .90, .86))
    out(custom(m, """
float h=max(640.-U.y*100.,0.);
float lit=exp(-h/110.)*.62*smoothstep(330.,150.,h)+exp(-h/300.)*.03;
float breath=.86+.08*sin(T*9.1+P.x*.01+sin(T*3.7)*2.)+.06*sin(T*23.+sin(T*7.)*3.);
return float3(1.,.345,.060)*lit*(.30+1.9*saturate(N.z))*smoothstep(-.55,.12,N.z)*breath;""", {
        'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'N': node(m, 'PixelNormalWS'), 'T': node(m, 'Time')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def autumn():
    """Bark where uv.x is below zero, else leaves; uv.x says how yellow they are."""
    m = b.new_material('M_AutumnTree', two_sided=True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'O': node(m, 'ObjectPositionWS')}
    code = k.NOISE + 'float leaf=step(0.,U.x);\n'
    color = custom(m, code + """
float3 bark=lerp(float3(.018,.016,.015),float3(.075,.070,.066),f.fbm((P-O)*float3(.11,.11,.03)));
float3 gold=lerp(float3(.115,.052,.014),float3(.330,.225,.048),saturate(U.x*1.15));
return lerp(bark,gold,leaf);""", pins)
    out(color, 'MP_BASE_COLOR')
    out(custom(m, code + 'return C*leaf*.55;', dict(pins, C=color)), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.72), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.25), 'MP_SPECULAR')
    out(custom(m, 'float w=T*1.15+P.x*.006+P.y*.008; return float3(sin(w)+.4*sin(w*2.7+P.z*.03),cos(w*.83),.35*sin(w*1.9+P.x*.05))*2.4*step(0.,U.x);', {
        'U': pins['U'], 'P': pins['P'], 'T': node(m, 'Time')}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def remains():
    """Black antlers like trunks, and the bones: old, brown-grey where the weather has washed them, black with soot and earth where they lie deep.
    uv.x: 0 antler, 1 leaf, 2 skull, 3 skeleton; uv.y: how deep in the shade a place is."""
    m = b.new_material('M_HornRemains', two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('tangent_space_normal', False)
    pins = {'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'O': node(m, 'ObjectPositionWS'), 'T': node(m, 'Time'), 'Lit': k.now(m, 'Lit')}
    code = k.NOISE + """float3 q=P-O; float kind=round(U.x), dent=saturate(U.y);
float horn=step(kind,.5), leaf=step(.5,kind)*step(kind,1.5), bone=step(1.5,kind);
float age=f.fbm(q*.06), fine=f.fbm(q*float3(.42,.42,.16));
"""
    out(custom(m, code + """
float3 black=lerp(float3(.0060,.0066,.0070),float3(.036,.032,.027),smoothstep(.36,.68,age*.5+fine*.5))*(1.-.75*dent);  // like wet wood, a little brown where it is rubbed
float crack=smoothstep(.055,.0,abs(f.fbm(q*float3(.21,.21,.07)+7.)-.5))*smoothstep(.42,.60,age);
float3 old=lerp(float3(.021,.017,.012),float3(.090,.075,.050),smoothstep(.34,.70,fine*.55+age*.45));  // charred: against the fire they stand dark, as in the game
old=lerp(old,float3(.020,.025,.012),.65*smoothstep(.54,.68,f.fbm(q*.045+20.)));  // moss
old=lerp(old,float3(.006,.0055,.005),saturate(max(1.15*dent,.80*crack)+.55*smoothstep(.58,.40,age)));  // soot
return horn*black+leaf*lerp(float3(.010,.016,.012),float3(.030,.046,.032),dent)+bone*old;""", pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return horn*lerp(.58,.86,fine)+leaf*.60+bone*lerp(.70,.92,fine);', pins, scalar=True), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.32), 'MP_SPECULAR')
    # Creases that run up the antlers like bark, pits in the bones
    out(custom(m, code.replace('float3 q=P-O;', 'float3 q=P-O; float3 g=0;') + """
float3 size=horn*float3(.62,.62,.085)+bone*float3(.75,.75,.40);
for(int i=0;i<2;i++){ float3 a=q*size*(i?2.7:1.); float e=.35;
  float at=f.n(a); g+=(float3(f.n(a+float3(e,0,0)),f.n(a+float3(0,e,0)),f.n(a+float3(0,0,e)))-at)/e*size/size.x*(i?.55:1.); }
g-=N*dot(g,N);
return normalize(N-g*(horn*.62+bone*.45));""", {**{k_: pins[k_] for k_ in 'UPO'}, 'N': node(m, 'VertexNormalWS')}), 'MP_NORMAL')
    out(custom(m, code + """
float vein=smoothstep(.50,.66,f.fbm(q*.075+float3(0,0,-T*.16)+f.fbm(q*.03)*1.6));
float e=(horn*(.25+.75*dent)*.55+bone*.35*dent)*vein*Lit*smoothstep(300.,40.,length(q.xy));  // it only breaks out of them when they are touched
return float3(.075,.62,.80)*e;""", pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


def materials():
    res = dict(Pillar=pillar_stone(), Autumn=autumn(), Remains=remains(),
               Pale=s.cleft_material('M_PaleStone', (2.4, 1.05), gain=1.05, streaks=.15, mossy=.22, tint=(.92, .92, 1.)),
               Great=s.cleft_material('M_GreatWall', (3.6, 1.6), gain=.95, streaks=.45, mossy=.30, tint=(.88, .87, .98)),
               Trunk=s.cleft_material('M_GreatTrunk', (3.1, 1.2), gain=.90, streaks=.55, mossy=.30, tint=(.84, .86, .96)))
    for name in ('Coal', 'Flame', 'FlameProxy', 'Ember'):
        res[name] = ue.load_asset(k.SLICE_MATS + 'M_' + name)
    res['Flicker'] = ue.load_asset(k.SLICE_MATS + 'M_FireFlicker')
    return res


# ---------------------------------------------------------------- things
def stand(name, mat, folder, at, yaw=0., size=1., tilt=(0., 0.), label=None, shadow=True):
    """A mesh with its own origin at a place."""
    a = b.register(actors.spawn_actor_from_class(ue.StaticMeshActor, V(*at), rot(tilt[0], tilt[1], yaw)), label or name, folder)
    a.static_mesh_component.set_static_mesh(s.G[name])
    a.static_mesh_component.set_material(0, s.M[mat])
    a.set_actor_scale3d(V(size, size, size))
    a.static_mesh_component.set_cast_shadow(shadow)
    return a


def unseen(label, at, size, r=None):
    """Something one walks on or into but does not see; build_journey.py makes it solid by its name."""
    a = b.put('Cube', 'Pale', 'Walk', at, size, r, 'Walk' + label, False)
    a.static_mesh_component.set_visibility(False)
    return a


def burning(x, y, z, yaw, power, reach, shadow, sparks):
    stand('SM_FirePillar', 'Pillar', 'Stairs', (x, y, z), yaw)
    s.flames(x, y, z + 640, power, reach, shadow, sparks)


def stairs():
    stand('SM_Stairs', 'Pale', 'Stairs', (0, 0, 0))
    a = math.radians(ws.SLOPE)
    # The surface one walks on lies a little lower than the edges of the steps; below, it goes on into the ground
    x0, x1 = ws.FOOT - 90, ws.TOP + 4
    long, mid = (x1 - x0) / math.cos(a), (x0 + x1) / 2
    z = ws.FOOT_Z + (mid - ws.FOOT) * math.tan(a) - 3
    unseen('Stairs', (mid + 40 * math.sin(a), 0, z - 40 * math.cos(a)), (long, 2 * ws.HALF, 80), rot(0, ws.SLOPE, 0))
    unseen('Landing', ((ws.TOP - 1480) / 2, 0, ws.TOP_Z - 52), (-1480 - ws.TOP, 1400, 100))
    for x in ws.PILLARS:
        for side in (-1, 1):
            z = ws.FOOT_Z + (x - ws.FOOT) * math.tan(a) - 30
            burning(x, side * ws.PILLAR_Y, min(z, ws.TOP_Z - 14), 90. * k.rng.randrange(4), 19., 1500, False, 14)
    for name in ('SM_GreatArch', 'SM_GreatWingL', 'SM_GreatWingR'):
        stand(name, 'Great', 'Wall', (ws.WALL_X, 0, ws.TOP_Z))
    # What has fallen from it lies beside the stairs and at their foot
    for n in range(46):
        if n < 26:
            x, y = k.R(-3700, -1900), k.R(930, 1900)
        else:
            x, y = k.R(-4600, -4000), k.rng.choice((-1, 1)) * k.R(620, 1500)
        name = k.rng.choice(('SM_AshlarA', 'SM_AshlarB', 'SM_BlockA', 'SM_BlockB', 'SM_BlockC'))
        s.place(s.G[name], 'Great', 'Wall', x, y, ground(x, y) - k.R(12, 45), rot(k.R(-26, 26), k.R(-26, 26), k.R(0, 360)), k.R(.8, 1.2), 'FallenStone')


def trunks():
    """They stand in the water on the left and go straight up out of the picture."""
    for name, x, y, size, yaw in (('SM_TrunkA', -6050, -1560, .92, 20), ('SM_TrunkB', -5250, -2050, 1., 140), ('SM_TrunkA', -4560, -1840, .80, 250), ('SM_TrunkB', -6900, -2650, 1.25, 80),
                                  ('SM_TrunkA', -3700, -3300, 1.0, 300), ('SM_TrunkB', -2700, -4400, 1.3, 10), ('SM_TrunkA', -5400, -3900, 1.1, 170), ('SM_TrunkB', -900, -4700, 1.5, 220),
                                  ('SM_TrunkA', 1500, -5200, 1.2, 60)):
        stand(name, 'Trunk', 'Trunks', (x, y, ws.WATER - 90), yaw, size)
        for _ in range(7):  # the stones they have grown through
            at, d = k.R(0, 2 * math.pi), k.R(1.15, 1.9) * (235 if name == 'SM_TrunkA' else 150) * size
            px, py = x + d * math.cos(at), y + d * math.sin(at)
            big = k.R(.5, 1.3)
            s.place(k.rng.choice(s.S['rock_moss_set_01']), 'rock_moss_set_01', 'Trunks', px, py, max(ground(px, py), ws.WATER - 90) - 40 * big, rot(k.R(-20, 20), k.R(-20, 20), k.R(0, 360)), big)


def trees():
    """Autumn: small trees along the road and round the square, bushes of the same leaves at the water."""
    spots = [(-4700, -1420, 1.45), (-3500, -1650, 1.7), (-2900, -1330, 1.2), (-2150, -1500, 1.5), (-3900, 1500, 1.3), (-3150, 1650, 1.5), (-2450, 1330, 1.15), (-4650, 1950, 1.6),
             (-1050, -1120, 1.25), (-560, 1180, 1.35), (560, -1240, 1.15), (780, 1290, 1.4), (1700, -1330, 1.3), (2250, 1420, 1.2), (3300, -1500, 1.45), (3650, 1250, 1.3), (-150, -1900, 1.5), (1250, 2100, 1.6), (2700, -2050, 1.4)]
    for x, y, size in spots:
        stand(k.rng.choice(('SM_TreeA', 'SM_TreeB')), 'Autumn', 'Trees', (x, y, max(ground(x, y), ws.WATER - 40) - 10), k.R(0, 360), size, (k.R(-5, 5), k.R(-5, 5)))
    for x, y, size in ((-7080, 760, .52), (-6820, 1010, .60), (-6480, 1230, .50), (-5900, 1420, .62), (-5250, 1500, .55), (-7250, -760, .42), (-4400, 900, .45), (-4250, -1350, .50)):
        for _ in range(3):
            px, py = x + k.R(-90, 90), y + k.R(-90, 90)
            stand(k.rng.choice(('SM_TreeA', 'SM_TreeB')), 'Autumn', 'Trees', (px, py, ground(px, py) - 150 * size), k.R(0, 360), size * k.R(.8, 1.2), (k.R(-14, 14), k.R(-14, 14)), 'Bush')


def bank():
    """Stones and plants round the pond."""
    big = [(m, 'rock_moss_set_01') for m in s.S['rock_moss_set_01']] + [(m, 'rock_moss_set_02') for m in s.S['rock_moss_set_02']]

    def rock(x, y, size, sink=45.):
        m, mat = k.rng.choice(big)
        s.place(m, mat, 'Court', x, y, max(ground(x, y), ws.WATER - 80) - sink * size, rot(k.R(-14, 14), k.R(-14, 14), k.R(0, 360)), size)
    for x, y, size in ((-4000, 1180, 2.1), (-4350, 1500, 2.6), (-4900, 1700, 2.3), (-3950, -1250, 1.7), (-4120, -820, .8), (-5600, 1750, 2.0), (-6300, 1800, 2.4), (-4750, -1500, 1.6), (-4050, 880, 1.0)):
        rock(x, y, size)
    for _ in range(90):
        x, y = k.R(-7500, -3900), k.R(-1500, 1800)
        wet = ws.pond(x, y)
        if .08 < wet < .8 or k.rng.random() < .25:
            if abs(y) < 330 and wet > .3:
                continue  # one can wade straight through
            rock(x, y, .12 + .5 * k.rng.random() ** 2.4)

    blades = {m: [] for m in s.S['grass_bermuda_01'] if not any(w in m.get_name() for w in ('dead', 'seedling', 'single'))}
    ferns, keys = {m: [] for m in s.S['fern_02']}, list(blades)
    for _ in range(60000):
        x, y = k.R(-7650, -3700), k.R(-1500, 2300)
        z = ground(x, y) - ws.WATER
        patch = noise(x / 210., y / 210., 33) + .55 * noise(x / 65., y / 65., 34)
        if z < -7 or patch < (.10 if z < 12 else .24) - .22 * smooth(900, 1500, y) - .25 * smooth(-6700, -7400, x):
            continue
        m = k.rng.choice(keys)
        blades[m].append(s.transform(m, x, y, ground(x, y) - 2, rot(k.R(-14, 14), k.R(-14, 14), k.R(0, 360)), k.R(1.9, 5.2)))
    heads = [(k.R(-7550, -6750), k.R(-1050, -330), 1.6) for _ in range(26)] + [(k.R(-7500, -6500), k.R(420, 1300), 1.2) for _ in range(22)]
    heads += [(k.R(-6500, -3950), k.rng.choice((-1, 1)) * k.R(700, 1500), 1.) for _ in range(44)]
    for hx, hy, size in heads:
        for _ in range(k.rng.randint(4, 8)):
            x, y = hx + k.rng.gauss(0, 55 * size), hy + k.rng.gauss(0, 55 * size)
            if ground(x, y) > ws.WATER - 4:
                m = k.rng.choice(list(ferns))
                ferns[m].append(s.transform(m, x, y, ground(x, y) - 3, rot(k.R(-14, 14), k.R(-14, 14), k.R(0, 360)), k.R(.9, 1.8) * size))
    for _ in range(9000):  # on what climbs beside the stairs
        x, y = k.R(-3900, -1760), k.R(900, 2300)
        if noise(x / 190., y / 190., 52) > -.05:
            m = k.rng.choice(keys)
            blades[m].append(s.transform(m, x, y, ground(x, y) - 2, rot(k.R(-14, 14), k.R(-14, 14), k.R(0, 360)), k.R(1.8, 4.4)))
    for kind, mat in ((blades, 'Grass'), (ferns, 'Fern')):
        for mesh, rows in kind.items():
            if rows:
                s.scatter(mesh, mat, 'Plants', rows)

    # A few slabs of the old way still lie at the bank
    slabs = {'SM_PavingA': [], 'SM_PavingB': []}
    for _ in range(26):
        near = k.rng.random() < .5
        x, y = (k.R(-7600, -6850), k.R(-330, 330)) if near else (k.R(-4450, -3960), k.R(-480, 480))
        name = k.rng.choice(sorted(slabs))
        slabs[name].append(s.transform(s.G[name], x, y, ground(x, y) - 34 + k.R(-5, 4), rot(k.R(-4, 4), k.R(-4, 4), k.R(-12, 12) + 90 * k.rng.randrange(4)), k.R(.8, 1.)))
    for name, rows in slabs.items():
        s.scatter(s.G[name], 'Flag', 'Court', rows)


def lights():
    """The fire at the bank throws its light over the water; a lamp at its foot lights the face one comes towards, as in the picture."""
    x, y = FIRE
    z = ground(x, y) - 25
    burning(x, y, z, 0., 170., 3800, True, 46)
    k.lamp('FootLight', 'Court', (x - 200, y + 20, z + 80), 44., (1., .43, .11), 900, 30, 'Flicker', .2)
    dots = []
    for n in range(330):
        px, py = (k.R(-7600, -3800), k.R(-2300, 1700)) if n < 230 else (k.R(-3800, -1700), k.R(-1500, 1300))
        size = k.R(.007, .020)
        dots.append(ue.Transform(V(px, py, max(ground(px, py), ws.WATER) + (0 if n < 230 else smooth(-3850, -1700, px) * 1000) + 30 + 620 * k.rng.random() ** 1.7), rot(), V(size, size, size)))
    s.scatter(b.SHAPES['Sphere'], 'Mote', 'Court', dots, shadow=False)


def build():
    for step in (stairs, trunks, trees, bank, lights):
        step()
        ue.log('SIOFRA court: ' + step.__name__)
