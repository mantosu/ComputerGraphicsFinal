"""Build the Siofra River blockout level. Run inside Unreal Editor 5.6.

Units are centimetres. +X runs from the lift down the river to the altar.
Re-running replaces only actors tagged TAG, so hand-placed actors survive.
"""
import math
import random

import unreal as ue

TAG = 'siofra_blockout'
MAP = '/Game/Maps/L_SiofraBlockout'
MATS = '/Game/Blockout'

rng = random.Random(1207)
R = rng.uniform

assets = ue.EditorAssetLibrary
mel = ue.MaterialEditingLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)

SHAPES = {n: ue.load_asset('/Engine/BasicShapes/' + n) for n in ('Cube', 'Cylinder', 'Cone', 'Sphere', 'Plane')}


# ---------------------------------------------------------------- materials
def new_material(name, unlit=False, two_sided=False, translucent=False):
    path = MATS + '/' + name
    if assets.does_asset_exist(path):
        mat = ue.load_asset(path)
        for _ in range(20):  # one call can leave nodes behind
            if not mel.get_num_material_expressions(mat):
                break
            mel.delete_all_material_expressions(mat)
        else:
            raise RuntimeError('cannot clear ' + path)
    else:
        mat = tools.create_asset(name, MATS, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property('two_sided', two_sided)
    if unlit:
        mat.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_UNLIT)
    if translucent:
        mat.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    return mat


def node(mat, kind, y=0, **props):
    n = mel.create_material_expression(mat, getattr(ue, 'MaterialExpression' + kind), -900, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def custom(mat, code, inputs, scalar=False, y=0):
    n = mel.create_material_expression(mat, ue.MaterialExpressionCustom, -400, y)
    pins = []
    for key in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property('input_name', key)
        pins.append(pin)
    n.set_editor_property('inputs', pins)
    n.set_editor_property('code', code)
    kind = ue.CustomMaterialOutputType
    n.set_editor_property('output_type', kind.CMOT_FLOAT1 if scalar else kind.CMOT_FLOAT3)
    for key, src in inputs.items():
        if not mel.connect_material_expressions(src, '', n, key):
            raise RuntimeError('cannot connect ' + key)
    return n


def out(n, prop):
    if not mel.connect_material_property(n, '', getattr(ue.MaterialProperty, prop)):
        raise RuntimeError('cannot connect ' + prop)


def finish(mat):
    mel.recompile_material(mat)
    assets.save_loaded_asset(mat)
    return mat


def build_materials():
    m = {}

    # Grey blockout with a 1 m checker, so sizes can be read off the screen.
    base = new_material('M_Blockout')
    tint = node(base, 'VectorParameter', 0, parameter_name='Tint', default_value=ue.LinearColor(.3, .33, .4, 1))
    pos = node(base, 'WorldPosition', 250)
    out(custom(base, 'float3 c=floor(P/100+.37); return T.rgb*(fmod(abs(c.x+c.y+c.z),2)<1?1.:.82);',
               {'T': tint, 'P': pos}), 'MP_BASE_COLOR')
    out(node(base, 'Constant', 500, r=.85), 'MP_ROUGHNESS')
    finish(base)
    for name, col in dict(Rock=(.12, .14, .2), Bank=(.16, .18, .2), Ruin=(.42, .42, .46), Far=(.2, .22, .32),
                          Lift=(.45, .34, .2), Human=(.9, .25, .1)).items():
        path = MATS + '/MI_' + name
        inst = ue.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
            'MI_' + name, MATS, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(inst, base)
        mel.set_material_instance_vector_parameter_value(inst, 'Tint', ue.LinearColor(*col, 1))
        assets.save_loaded_asset(inst)
        m[name] = inst

    # Cave ceiling that reads as a night sky.
    sky = new_material('M_StarCeiling', unlit=True, two_sided=True)
    out(custom(sky, """
struct F {
  float h(float3 p){ return frac(sin(dot(p,float3(127.1,311.7,74.7)))*43758.5453); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ float s=0,a=.5; for(int k=0;k<5;k++){ s+=a*n(p); p=p*2.03+7.1; a*=.5; } return s; }
} f;
float3 d=-normalize(V);
float cloud=smoothstep(.42,.8,f.fbm(d*3.1+f.fbm(d*5.)*.9));
float band=exp(-7.*abs(d.y*.8+.18*sin(d.x*4.)-.06));
float3 col=float3(.006,.012,.035);
col+=cloud*(.25+band)*lerp(float3(.05,.11,.34),float3(.06,.36,.46),f.fbm(d*4.+3.));
for(int k=0;k<3;k++){
  float s=70.+k*75.;
  float3 p=d*s,c=floor(p);
  float3 o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float keep=step(.93-.03*band,f.h(c+53.));
  float r=length(frac(p)-o);
  col+=keep*exp(-r*r*150.)*lerp(float3(.45,.75,1.),float3(1.,.85,.7),f.h(c+71.))*(6.-k*1.5);
}
return col*smoothstep(-.08,.22,d.z);
""", {'V': node(sky, 'CameraVectorWS')}), 'MP_EMISSIVE_COLOR')
    m['Stars'] = finish(sky)

    water = new_material('M_Water')
    out(node(water, 'Constant3Vector', 0, constant=ue.LinearColor(.22, .4, .5, 1)), 'MP_BASE_COLOR')
    out(node(water, 'Constant', 80, r=.75), 'MP_METALLIC')  # stylised: mirrors the ceiling even when seen from above
    out(node(water, 'Constant', 150, r=.06), 'MP_ROUGHNESS')
    out(custom(water, """
float2 u=P.xy/100.;
float a=sin(u.x*1.1+T*.7+sin(u.y*.7))+.5*sin(u.x*2.7-u.y*1.9-T*1.1);
float b=cos(u.y*1.3-T*.6+sin(u.x*.8))+.5*sin(u.y*3.1+u.x*1.3+T*.9);
return normalize(float3(a*.018,b*.018,1));
""", {'P': node(water, 'WorldPosition', 300), 'T': node(water, 'Time', 450)}, y=300), 'MP_NORMAL')
    m['Water'] = finish(water)

    fire = new_material('M_Fire', unlit=True)
    out(node(fire, 'Constant3Vector', 0, constant=ue.LinearColor(14, 5.2, 1.1, 1)), 'MP_EMISSIVE_COLOR')
    m['Fire'] = finish(fire)

    spirit = new_material('M_Spirit', unlit=True, translucent=True)
    fres = node(spirit, 'Fresnel', 0, exponent=2.2, base_reflect_fraction=.06)
    out(custom(spirit, 'return lerp(float3(.12,.5,.8),float3(1.6,3.6,4.2),F);', {'F': fres}), 'MP_EMISSIVE_COLOR')
    out(custom(spirit, 'return saturate(.22+.7*F);', {'F': fres}, scalar=True, y=300), 'MP_OPACITY')
    m['Spirit'] = finish(spirit)
    return m


# ---------------------------------------------------------------- placement
def register(actor, label, folder):
    actor.set_actor_label(label)
    actor.set_folder_path('Siofra/' + folder)
    actor.tags = [ue.Name(TAG)]
    return actor


def put(shape, mat, folder, pos, size, rot=None, label=None, shadow=True):
    """Place a basic shape; size is its full extent in cm."""
    a = actors.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(*pos), rot or ue.Rotator())
    c = a.static_mesh_component
    c.set_mobility(ue.ComponentMobility.MOVABLE if folder == 'Lift' else ue.ComponentMobility.STATIC)
    c.set_static_mesh(SHAPES[shape])
    c.set_material(0, M[mat])
    c.set_cast_shadow(shadow)
    a.set_actor_scale3d(ue.Vector(*(s / 100. for s in size)))
    return register(a, label or folder + '_' + shape, folder)


def yaw(deg):
    return ue.Rotator(roll=0, pitch=0, yaw=deg)


def box(mat, folder, x, y, top, w, d, h, ang=0, label=None):
    """Box given by the height of its top face."""
    return put('Cube', mat, folder, (x, y, top - h / 2.), (w, d, h), yaw(ang), label)


def drum(mat, folder, x, y, z, dia, h, label=None, shape='Cylinder'):
    return put(shape, mat, folder, (x, y, z + h / 2.), (dia, dia, h), yaw(R(0, 360)), label)


def limb(mat, folder, p, q, dia):
    p, q = ue.Vector(*p), ue.Vector(*q)
    d = q.subtract(p)
    mid = p.add(q).multiply_float(.5) if hasattr(p, 'multiply_float') else ue.Vector(
        (p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2)
    put('Cylinder', mat, folder, (mid.x, mid.y, mid.z), (dia, dia, d.length()), ue.MathLibrary.make_rot_from_z(d),
        shadow=False)


def column(mat, folder, x, y, z, dia, h, broken=False):
    drum(mat, folder, x, y, z, dia * 1.7, 70)
    drum(mat, folder, x, y, z + 70, dia, h)
    if not broken:
        drum(mat, folder, x, y, z + 70 + h, dia * 1.6, 90)


def human(x, y, z):
    drum('Human', 'ScaleFigures', x, y, z, 45, 150, 'Human_180cm')
    put('Sphere', 'Human', 'ScaleFigures', (x, y, z + 165), (28, 28, 30))


# River centre line and half width
def cy(x):
    return -1800 + 900 * math.sin(x / 4200.)


def half(x, side):
    return 1000 + 180 * math.sin(x / 1700. + side * 1.3)


DOME = (15000, 0, 26000, 14000)  # centre x, centre y, horizontal radius, height


ALTAR_X = 26000
ALTAR_TOP = 420


def build_cavern():
    a = put('Sphere', 'Stars', 'Cavern', (DOME[0], DOME[1], 0), (DOME[2] * 2, DOME[2] * 2, DOME[3] * 2),
            label='StarCeiling', shadow=False)
    c = a.static_mesh_component
    c.set_editor_property('affect_dynamic_indirect_lighting', False)
    c.set_editor_property('affect_distance_field_lighting', False)
    c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    put('Plane', 'Water', 'River', (15000, 0, 0), (52000, 30000, 100), label='WaterPlane')

    # Side walls, the cliff behind the lift and the far end
    for side in (-1, 1):
        for i in range(46):
            x = -3500 + i * 850 + R(-300, 300)
            y = side * (9000 + R(0, 2500) + 1800 * math.sin(i * .45 + side))
            h = R(2600, 6200)
            put('Cube', 'Rock', 'Cavern', (x, y, h / 2 - 400), (R(1300, 2600), R(1800, 4200), h + 800),
                ue.Rotator(roll=R(-9, 9), pitch=R(-9, 9), yaw=R(0, 90)), 'Wall')
    for i in range(14):
        y = -9000 + i * 1380
        h = R(8500, 11000)
        put('Cube', 'Rock', 'Cavern', (-2600 - abs(y) * .12 + R(-300, 300), y, h / 2), (2200, 1900, h),
            yaw(R(-14, 14)), 'Cliff')

    # Continuous rock ridge where the ceiling meets the walls; open behind the altar
    for i in range(40):
        t = -math.pi + 2 * math.pi * (i + .5) / 40
        if abs(t) < .3:
            continue
        x, y = DOME[0] + DOME[2] * .92 * math.cos(t), DOME[2] * .92 * math.sin(t)
        h = R(6500, 9500)
        put('Cube', 'Rock', 'Cavern', (x, y, h / 2 - 500), (R(5000, 6500), R(5000, 6500), h + 1000),
            ue.Rotator(roll=R(-10, 10), pitch=R(-10, 10), yaw=math.degrees(t) + R(-20, 20)), 'Ridge')


def build_banks():
    for i in range(54):
        x = -1800 + i * 600
        ang = math.degrees(math.atan(900 / 4200. * math.cos(x / 4200.)))
        for side in (-1, 1):
            edge = cy(x) + side * half(x, side)
            box('Bank', 'Banks', x, edge + side * 1300, R(70, 110), 700, 2600, 320, ang, 'Bank')
            box('Rock', 'Banks', x, edge + side * 5900, 430 + 120 * math.sin(x / 2600. + side), 900, 7200, 1000, ang,
                'Terrace')
        if i % 2:
            s = rng.choice((-1, 1))
            put('Sphere', 'Rock', 'Banks', (x, cy(x) + s * half(x, s) * R(.75, 1.1), R(-20, 40)),
                (R(120, 420), R(120, 420), R(80, 260)), yaw(R(0, 360)), 'Boulder')


def build_lift():
    top, deck = 11200, 600
    # Closed shaft above, open frame below: the view opens at z = 3500
    for dx, dy, w, d in ((-380, 0, 60, 820), (380, 0, 60, 820), (0, -380, 820, 60), (0, 380, 820, 60)):
        box('Lift', 'LiftShaft', dx, dy, top, w, d, top - 3500, label='ShaftWall')
    for dx in (-360, 360):
        for dy in (-360, 360):
            box('Lift', 'LiftShaft', dx, dy, 3500, 70, 70, 3500 - deck, label='LiftFrame')
    for z in (1500, 2500, 3500):
        for dx, dy, w, d in ((-360, 0, 50, 720), (0, -360, 720, 50), (0, 360, 720, 50)):
            box('Lift', 'LiftShaft', dx, dy, z, w, d, 50, label='LiftBrace')
    for i, z in enumerate((3900, 5200, 6500, 7800, 9100, 10400)):
        lamp = register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(0, 290 * (-1) ** i, z)),
                        'ShaftLamp_%d' % (i + 1), 'LiftShaft')
        c = lamp.point_light_component
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
        c.set_intensity(9)
        c.set_light_color(ue.LinearColor(1, .55, .25, 1))
        c.set_attenuation_radius(1400)
    put('Cylinder', 'Lift', 'Lift', (0, 0, deck + 20), (620, 620, 40), label='LiftCar')
    box('Ruin', 'Landing', 100, 0, deck, 1900, 2000, 900, label='LandingDeck')
    for i in range(11):
        box('Ruin', 'Landing', 1110 + i * 110, 60, deck - 45 * (i + 1), 112, 900, 400, label='Stair')
    for side in (-1, 1):
        column('Ruin', 'Landing', 850, side * 850, deck, 150, 1500, broken=side > 0)


def build_ruins():
    for side in (-1, 1):
        prev = None
        for i in range(12):
            x = 3600 + i * 1750
            y = cy(x) + side * 2500
            broken = rng.random() < .28
            h = R(500, 1500) if broken else 3200
            column('Ruin', 'Colonnade', x, y, 90, R(300, 360), h, broken)
            if broken:
                put('Cylinder', 'Ruin', 'Colonnade', (x + R(200, 600), y - side * R(400, 700), 230),
                    (300, 300, R(700, 1300)), ue.Rotator(roll=90, pitch=0, yaw=R(0, 180)), 'FallenDrum')
            elif prev and rng.random() < .7:
                px, py, ph = prev
                put('Cube', 'Ruin', 'Colonnade', ((x + px) / 2, (y + py) / 2, 250 + (h + ph) / 2 + 60),
                    (math.hypot(x - px, y - py) + 300, 420, 240),
                    ue.Rotator(roll=0, pitch=math.degrees(math.atan2(h - ph, x - px)),
                               yaw=math.degrees(math.atan2(y - py, x - px))), 'Lintel')
            prev = None if broken else (x, y, h)

    # Broken aqueduct across the river, between two fires and two column pairs
    x = 13000
    for k, gap in ((-3, 0), (-2, 0), (-1, 1), (1, 1), (2, 0), (3, 0)):
        y = cy(x) + k * 1500
        box('Ruin', 'Aqueduct', x, y, 2300, 420, 420, 2500, label='Pier')
        box('Ruin', 'Aqueduct', x, y + (250 * (1 if k < 0 else -1) if gap else 0), 2560, 620,
            1000 if gap else 1520, 260, label='Deck')

    # Skyline of the buried city
    for i in range(34):
        # Leave a gap behind the altar so the spirit stands against the stars
        off = rng.choice((-1, 1)) * R(3200, 10500)
        y = cy(ALTAR_X) + off
        x = R(30500, 35500)
        w, h = R(500, 1300), R(1800, 4200) + (2600 if abs(off) < 5500 else 0)
        box('Far', 'Skyline', x, y, h, w, w * R(.8, 1.3), h + 200, R(0, 45), 'Tower')
        drum('Far', 'Skyline', x, y, h, w * 1.05, R(400, 1500), 'Spire', 'Cone')


def build_fires():
    for i in range(8):
        x = 4300 + i * 2500
        side = 1 if i % 2 == 0 else -1
        y = cy(x) + side * 1480
        drum('Ruin', 'Fires', x, y, 90, 190, 60)
        drum('Ruin', 'Fires', x, y, 150, 90, 230)
        drum('Ruin', 'Fires', x, y, 380, 190, 50)
        put('Cone', 'Fire', 'Fires', (x, y, 500), (110, 110, 150), label='Flame_%d' % (i + 1), shadow=False)
        light = register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(x, y, 560)),
                         'FireLight_%d' % (i + 1), 'Fires')
        c = light.point_light_component
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
        c.set_intensity(90)
        c.set_light_color(ue.LinearColor(1, .48, .16, 1))
        c.set_attenuation_radius(3200)


def build_altar():
    y = cy(ALTAR_X)
    for i, dia in enumerate((6400, 5600, 4800, 4000)):
        drum('Ruin', 'Altar', ALTAR_X, y, -200, dia, 200 + ALTAR_TOP * (i + 1) / 4., 'AltarStep')
    for i in range(9):
        a = math.radians(-80 + i * 20)
        column('Ruin', 'Altar', ALTAR_X + 2350 * math.cos(a), y + 2350 * math.sin(a), 200, 260, 3000 + 250 * (i % 2))

    # Ancestor spirit stand-in, facing the visitor (-X). About 11 m to the antler tips.
    def p(x, yy, z, s=250.):
        return ALTAR_X + 300 + x * s, y + yy * s, ALTAR_TOP + z * s

    f = 'Spirit'
    put('Sphere', 'Spirit', f, p(.1, 0, 1.75), (620, 250, 300), label='SpiritBody', shadow=False)
    put('Sphere', 'Spirit', f, p(-.75, 0, 1.95), (320, 230, 330), label='SpiritChest', shadow=False)
    for fx, knee in ((-.8, -.86), (.95, 1.12)):
        for s in (-.3, .3):
            limb('Spirit', f, p(fx, s, 1.6), p(knee, s, .8), 62)
            limb('Spirit', f, p(knee, s, .8), p(fx, s, 0), 40)
    limb('Spirit', f, p(-1, 0, 2.15), p(-1.5, 0, 3.05), 120)
    put('Sphere', 'Spirit', f, p(-1.72, 0, 3.1), (250, 105, 110), ue.Rotator(roll=0, pitch=18, yaw=0), 'SpiritHead',
        shadow=False)
    for s in (-1, 1):
        a, b, c, d = p(-1.5, .1 * s, 3.25), p(-1.2, .6 * s, 3.7), p(-1.35, 1.05 * s, 4.2), p(-1.6, .95 * s, 4.65)
        for q, r, w in ((a, b, 30), (b, c, 26), (c, d, 20)):
            limb('Spirit', f, q, r, w)
        for q, tip in ((b, (-1.75, .6, 4.15)), (b, (-.8, .85, 4.1)), (c, (-1.0, 1.4, 4.5)), (c, (-1.75, 1.4, 4.4))):
            limb('Spirit', f, q, p(tip[0], tip[1] * s, tip[2]), 16)
    glow = register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(*p(-.6, 0, 2.2))), 'SpiritLight', f)
    c = glow.point_light_component
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(260)
    c.set_light_color(ue.LinearColor(.3, .8, 1, 1))
    c.set_attenuation_radius(5000)


def build_light():
    moon = register(actors.spawn_actor_from_class(ue.DirectionalLight, ue.Vector(0, 0, 3000),
                                                  ue.Rotator(roll=0, pitch=-58, yaw=155)), 'CeilingGlow', 'Lighting')
    c = moon.get_component_by_class(ue.DirectionalLightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_intensity(.55)
    c.set_light_color(ue.LinearColor(.42, .66, 1, 1))

    sky = register(actors.spawn_actor_from_class(ue.SkyLight, ue.Vector(15000, 0, 2500)), 'StarAmbient', 'Lighting')
    c = sky.light_component
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('sky_distance_threshold', 9000)
    c.set_intensity(2.2)

    fog = register(actors.spawn_actor_from_class(ue.ExponentialHeightFog, ue.Vector(0, 0, 0)), 'CaveMist', 'Lighting')
    c = fog.component
    c.set_fog_density(.012)
    c.set_fog_height_falloff(.06)
    c.set_fog_max_opacity(.8)
    c.set_editor_property('fog_inscattering_luminance', ue.LinearColor(.012, .035, .06, 1))
    c.set_volumetric_fog(True)
    c.set_volumetric_fog_distance(16000)

    vol = register(actors.spawn_actor_from_class(ue.PostProcessVolume, ue.Vector(0, 0, 0)), 'Grade', 'Lighting')
    vol.set_editor_property('unbound', True)
    s = vol.get_editor_property('settings')
    for k, v in dict(auto_exposure_method=ue.AutoExposureMethod.AEM_MANUAL,
                     auto_exposure_apply_physical_camera_exposure=False,
                     auto_exposure_bias=1.4, bloom_intensity=.8, vignette_intensity=.35).items():
        s.set_editor_property('override_' + k, True)
        s.set_editor_property(k, v)
    vol.set_editor_property('settings', s)


def build_cameras():
    def cam(name, eye, target, focal):
        eye, target = ue.Vector(*eye), ue.Vector(*target)
        a = register(actors.spawn_actor_from_class(ue.CineCameraActor, eye,
                                                   ue.MathLibrary.find_look_at_rotation(eye, target)), name, 'Cameras')
        c = a.get_cine_camera_component()
        c.set_editor_property('current_focal_length', focal)
        focus = c.get_editor_property('focus_settings')
        focus.set_editor_property('focus_method', ue.CameraFocusMethod.DISABLE)
        c.set_editor_property('focus_settings', focus)

    f5 = 4300 + 4 * 2500
    cam('Shot_01_Shaft', (-220, 0, 6900), (120, 0, 600), 14)
    cam('Shot_02_Reveal', (-250, 0, 3260), (9000, -900, 3100), 16)
    cam('Shot_03_River', (6300, cy(6300) + 1350, 270), (14000, cy(14000) + 200, 1500), 20)
    cam('Shot_04_Fire', (f5 - 900, cy(f5) + 900, 230), (f5 + 400, cy(f5) + 1500, 620), 24)
    cam('Shot_05_Spirit', (ALTAR_X - 3000, cy(ALTAR_X) - 900, 620), (ALTAR_X, cy(ALTAR_X), 1150), 22)
    cam('Shot_06_Overview', (2500, 6500, 6200), (16000, -2500, 600), 18)

    register(actors.spawn_actor_from_class(ue.PlayerStart, ue.Vector(500, 0, 720)), 'PlayerStart', 'Gameplay')
    human(780, 60, 600)
    human(8200, cy(8200) + 1500, 90)
    human(f5 + 120, cy(f5) + 1250, 90)
    human(ALTAR_X - 1500, cy(ALTAR_X) - 250, ALTAR_TOP)


def open_level():
    if assets.does_asset_exist(MAP):
        levels.load_level(MAP)
        for a in actors.get_all_level_actors():
            if a.actor_has_tag(TAG):
                actors.destroy_actor(a)
    elif not levels.new_level(MAP):
        raise RuntimeError('cannot create ' + MAP)


if __name__ == '__main__':  # build_slice.py imports the helpers above
    open_level()
    M = build_materials()
    for step in (build_cavern, build_banks, build_lift, build_ruins, build_fires, build_altar, build_light,
                 build_cameras):
        step()
        ue.log('SIOFRA step done: ' + step.__name__)
    if not levels.save_current_level():
        raise RuntimeError('cannot save ' + MAP)
    ue.log('SIOFRA blockout saved, actors: %d' % len(actors.get_all_level_actors()))
