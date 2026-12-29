"""Build one test stage per boss candidate: L_Boss_Walker, L_Boss_Bearer, L_Boss_Weaver. Run inside Unreal Editor 5.6.

The stages are places of our own, separate from the river level: open water with its own sky, light and stones.
Needs the SM_Boss* meshes from make_slice_meshes.py and the materials that build_slice.py makes.
"""
import math
import os
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import boss_mesh as bm  # noqa: E402
import build_blockout as b  # noqa: E402
import build_slice as s  # noqa: E402

b.TAG = 'siofra_boss'
b.MATS = '/Game/Boss/Materials'
node, custom, out, finish, rot, actors = b.node, b.custom, b.out, b.finish, s.rot, b.actors
SLICE_MATS = '/Game/Slice/Materials/'


# ---------------------------------------------------------------- materials
NOISE = """
struct F {
  float h(float3 p){ p=frac(p*.3183+.1); p*=17.; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ return .5*n(p)+.27*n(p*2.1+3.)+.15*n(p*4.3+7.)+.08*n(p*8.7+1.); }
} f;
"""


def constant(m, *v):
    return node(m, 'Constant', r=v[0]) if len(v) == 1 else node(m, 'Constant3Vector', constant=ue.LinearColor(*v, 1))


def sky_material(name, low, high, glow, power, side):
    """Layered mist instead of stars. glow sits on the horizon towards side (+1 or -1 along X)."""
    m = b.new_material(name, unlit=True, two_sided=True)
    out(custom(m, NOISE + """
float3 d=-normalize(V);
float up=saturate(d.z);
float veil=f.fbm(float3(d.xy*2.2,d.z*7.)+f.fbm(d*3.)*1.3);
float3 c=lerp(float3(%f,%f,%f),float3(%f,%f,%f),pow(up,%f));
c*=.62+.76*veil;
float g=exp(-pow(d.z/.17,2.))*pow(saturate(d.x*%f*.5+.5),9.);
return c+float3(%f,%f,%f)*g*(.55+.9*veil);""" % (*low, *high, power, side, *glow), {'V': node(m, 'CameraVectorWS')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def cloth_material():
    m = b.new_material('M_BossCloth', two_sided=True)
    p = node(m, 'WorldPosition')
    weave = s.sample(m, s.tex('mossy_rock_Displacement'), s.world_uv(m, .9), 'MASKS')
    out(custom(m, 'return float3(.010,.011,.013)*(.35+1.5*W.r);', {'W': weave}), 'MP_BASE_COLOR')
    out(custom(m, 'return lerp(.34,.8,W.r)*lerp(.55,1.,saturate(P.z/260.));', {'W': weave, 'P': p}, scalar=True), 'MP_ROUGHNESS')
    return finish(m)


def bone_material():
    m = b.new_material('M_BossBone', two_sided=True)
    grain = s.sample(m, s.tex('marble_rock_01_Displacement'), s.world_uv(m, .45), s.kind_of(s.tex('marble_rock_01_Displacement')))
    out(custom(m, 'return lerp(float3(.13,.10,.075),float3(.60,.56,.49),smoothstep(.2,.62,G.r));', {'G': grain}), 'MP_BASE_COLOR')
    out(constant(m, .52), 'MP_ROUGHNESS')
    return finish(m)


def glow_material(name, col):
    m = b.new_material(name, unlit=True, two_sided=True)
    out(constant(m, *col), 'MP_EMISSIVE_COLOR')
    return finish(m)


def cold_fire_material():
    """V runs from the root of the flame (0) to its tip (1)."""
    m = b.new_material('M_BossColdFire', unlit=True, two_sided=True)
    out(custom(m, 'return lerp(float3(9.,10.5,12.),float3(1.6,2.5,4.),smoothstep(.15,1.,U.y));', {'U': node(m, 'TextureCoordinate')}),
        'MP_EMISSIVE_COLOR')
    return finish(m)


def film_material():
    """Running water: clear in the middle, bright where it turns away from the eye, torn into streams below."""
    m = b.new_material('M_BossFilm', two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_UNLIT)
    code = NOISE + """
float2 u=float2(P.x*.7+P.y,P.z);
float flow=f.fbm(float3(u.x/19.,u.y/420.+T*1.2,3.));
float fine=f.fbm(float3(u.x/6.,u.y/260.+T*1.6,9.));
float rim=pow(1.-saturate(abs(dot(normalize(N),normalize(V)))),2.2);
float hold=smoothstep(U.y*.62-.12,U.y*.62+.16,flow)*smoothstep(0.,.05,U.x)*smoothstep(0.,.05,1.-U.x)*smoothstep(0.,.03,U.y);
float spark=smoothstep(.62,.82,fine);
"""
    pins = {'P': node(m, 'WorldPosition'), 'T': node(m, 'Time'), 'U': node(m, 'TextureCoordinate'), 'N': node(m, 'VertexNormalWS'),
            'V': node(m, 'CameraVectorWS')}
    out(custom(m, code + 'return float3(.30,.36,.38)*(.16+.7*rim+.7*spark);', pins), 'MP_EMISSIVE_COLOR')
    out(custom(m, code + 'return saturate(.08+.38*rim+.22*spark)*hold;', pins, scalar=True), 'MP_OPACITY')
    return finish(m)


def hide_material():
    """River stones with moss on top. U holds how deep in a crack a point lies; the cracks breathe green."""
    m = b.new_material('M_BossHide', two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('tangent_space_normal', False)
    p, n = node(m, 'WorldPosition'), node(m, 'VertexNormalWS')
    pins = {'P': p, 'N': n, 'U': node(m, 'TextureCoordinate')}
    planes = [('X', 'P.yz'), ('Y', 'P.xz'), ('Z', 'P.xy')]
    look = {}
    for tag, name, metres in (('S', 'marble_rock_01', 2.6), ('G', 'mossy_rock', 2.1)):
        for axis, uv in planes:
            at = s.custom2(m, 'return %s/%f;' % (uv, metres * 100), {'P': p})
            look[tag + axis] = s.sample(m, s.tex(name + '_Diffuse'), at)
            look['N' + tag + axis] = s.sample(m, s.tex(name + '_nor_dx'), at, 'NORMAL')
    code = """
float3 w=pow(abs(N),4.); w/=dot(w,1.);
"""
    moss = """
float grit=dot(GZ.rgb,float3(.3,.59,.11));
float moss=smoothstep(.35,.85,N.z+(grit-.2)*1.4)*(1.-smoothstep(.3,.8,U.x));
float wet=saturate(1.-(P.z-90.)/260.);
"""
    color = {k: look[k] for k in ('SX', 'SY', 'SZ', 'GX', 'GY', 'GZ')}
    out(custom(m, code + moss + """
float3 a=SX.rgb*w.x+SY.rgb*w.y+SZ.rgb*w.z;
a=lerp(a,dot(a,float3(.3,.59,.11)).xxx,.7)*float3(.62,.66,.60)*.62;
float3 g=GX.rgb*w.x+GY.rgb*w.y+GZ.rgb*w.z;
g=lerp(g,dot(g,float3(.3,.59,.11)).xxx,.35)*float3(.50,.58,.36)*.7;
return lerp(a,g,moss)*(1.-.75*U.x)*lerp(1.,.5,wet);""", dict(pins, **color)), 'MP_BASE_COLOR')
    out(custom(m, code + moss + 'return lerp(lerp(.72,.95,moss),.24,wet);', dict(pins, GZ=look['GZ']), scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + """
float3 x=NSX.xyz*w.x*.5+NGX.xyz*w.x*.5, y=NSY.xyz*w.y*.5+NGY.xyz*w.y*.5, z=NSZ.xyz*w.z*.5+NGZ.xyz*w.z*.5;
return normalize(N+float3(0,x.x,x.y)+float3(y.x,0,y.y)+float3(z.x,z.y,0));""",
               dict(pins, **{k: v for k, v in look.items() if k[0] == 'N'})), 'MP_NORMAL')
    out(custom(m, NOISE + """
float vein=pow(smoothstep(.6,1.,U.x),2.);
float where=smoothstep(.52,.74,f.n(P/330.+4.))*smoothstep(760.,300.,P.z);
float breath=.65+.35*sin(T*.9-P.x/420.);
return float3(.20,.55,.16)*vein*where*.75*breath;""", dict(pins, T=node(m, 'Time'))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def eye_material(name, iris, core, slit, gain):
    """Almond eye on a disc whose UV runs -1..1. slit is the width of the upright pupil."""
    m = b.new_material(name, unlit=True, two_sided=True)
    out(custom(m, NOISE + """
float2 u=U; float r=length(u);
float open=smoothstep(.0,.07,.46*pow(saturate(1.-u.x*u.x*1.06),.8)-abs(u.y+.03));
float ray=.6*f.n(float3(atan2(u.y,u.x)*9.,r*3.,1.))+.4*f.n(float3(atan2(u.y,u.x)*23.,r*5.,4.));
float pupil=smoothstep(.85,1.25,length(float2(u.x/%f,u.y/.40)));
float edge=smoothstep(.56,.44,r);
float3 c=lerp(float3(%f,%f,%f),float3(%f,%f,%f),smoothstep(.10,.42,r))*(.25+1.3*ray*ray);
return c*open*(pupil*edge+.05)*%f;""" % (slit, *core, *iris, gain), {'U': node(m, 'TextureCoordinate')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def web_material():
    """Strands are near black with a cold rim; the skin between them (u = 3) is frayed full of holes."""
    m = b.new_material('M_BossWeb', two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_MASKED)
    u, p = node(m, 'TextureCoordinate'), node(m, 'WorldPosition')
    out(constant(m, .012, .013, .017), 'MP_BASE_COLOR')
    out(constant(m, .38), 'MP_ROUGHNESS')
    out(custom(m, NOISE + 'if(U.x<2.) return 1.; float n=f.fbm(P/260.)+.35*f.fbm(P/60.+9.); return n>.80?1.:0.;', {'U': u, 'P': p}, scalar=True),
        'MP_OPACITY_MASK')
    return finish(m)


def thread_material():
    m = b.new_material('M_BossThread', unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    code = NOISE + 'float bead=pow(f.n(float3(P.xy/26.,P.z/95.+T*.35)),7.);float rim=1.-pow(abs(U.x*2.-1.),2.);\n'
    pins = {'P': node(m, 'WorldPosition'), 'U': node(m, 'TextureCoordinate'), 'T': node(m, 'Time')}
    out(custom(m, code + 'return lerp(float3(.30,.36,.46),float3(.75,.95,1.25),bead)*(.20+2.6*bead)*lerp(.5,1.3,U.y);', pins), 'MP_EMISSIVE_COLOR')
    out(custom(m, code + 'return saturate(.42+bead*2.)*rim*smoothstep(0.,.06,U.y)*smoothstep(0.,.05,1.-U.y);', pins, scalar=True), 'MP_OPACITY')
    return finish(m)


def build_materials():
    m = {k: ue.load_asset(SLICE_MATS + 'MI_' + k) for k in ('coastal_cliff_02', 'mountainside', 'boulder_01', 'rock_moss_set_01',
                                                            'rock_moss_set_02', 'Stone', 'Pebble')}
    m.update({k: ue.load_asset(SLICE_MATS + 'M_' + k) for k in ('Ground', 'Fern', 'Grass')})
    m.update(
        SkyWalker=sky_material('M_BossSkyWalker', (.34, .345, .335), (.10, .104, .11), (.30, .045, .025), .5, 1),
        SkyBearer=sky_material('M_BossSkyBearer', (.10, .125, .085), (.012, .018, .017), (.34, .26, .10), .45, 1),
        SkyWeaver=sky_material('M_BossSkyWeaver', (.030, .036, .046), (.046, .056, .076), (.05, .065, .09), .8, 1),
        WaterWalker=s.water_material('M_BossWaterWalker', (.03, .03, .029), .35),
        WaterBearer=s.water_material('M_BossWaterBearer', (.02, .025, .016), 1.),
        WaterWeaver=s.water_material('M_BossWaterWeaver', (.008, .010, .013), .5),
        Cloth=cloth_material(), Bone=bone_material(), ColdFire=cold_fire_material(), Film=film_material(),
        Tassel=glow_material('M_BossTassel', (.16, .009, .005)), Hide=hide_material(),
        BearerEye=eye_material('M_BossBearerEye', (.85, .36, .05), (1., .78, .30), .15, 2.6),
        WeaverEye=eye_material('M_BossWeaverEye', (.22, .42, .75), (.85, 1., 1.15), .09, 3.2),
        Web=web_material(), Thread=thread_material(), Void=glow_material('M_BossVoid', (0, 0, 0)))
    return m


# ---------------------------------------------------------------- stage
def part(name, mat, x=0., y=0., z=0., yaw=0., shadow=True, folder='Boss'):
    """A mesh kept in its own coordinates, so the parts of one boss line up."""
    a = actors.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(x, y, z), rot(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(G[name])
    c.set_material(0, M[mat])
    c.set_cast_shadow(shadow)
    b.register(a, name, folder)
    return c


def light(kind, label, at, col, power, radius, r=None):
    a = b.register(actors.spawn_actor_from_class(kind, ue.Vector(*at), r or rot()), label, 'Lighting')
    c = a.get_component_by_class(ue.LightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(power)
    c.set_light_color(ue.LinearColor(*col, 1))
    c.set_attenuation_radius(radius)
    c.set_editor_property('specular_scale', 0. if kind == ue.PointLight else 1.)  # no lamp dots on the water
    c.set_editor_property('volumetric_scattering_intensity', 0. if kind == ue.SpotLight else .6)
    return c


def stage(name, key, key_power, key_rot, fog, density, bias, sky_power=1.):
    """Water to the horizon under a mist dome, one key light, volumetric fog and a fixed exposure."""
    dome = b.put('Sphere', 'Sky' + name, 'Stage', (0, 0, -2500), (60000, 60000, 40000), label='MistDome', shadow=False).static_mesh_component
    dome.set_editor_property('affect_distance_field_lighting', False)
    dome.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    b.put('Plane', 'Water' + name, 'Stage', (0, 0, 0), (90000, 90000, 100), label='Water', shadow=False)
    b.put('Plane', 'Void', 'Stage', (0, 0, -900), (90000, 90000, 100), label='Deep', shadow=False)
    b.build_light()
    named = {a.get_actor_label(): a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG)}
    named['CeilingGlow'].set_actor_rotation(key_rot, False)
    c = named['CeilingGlow'].get_component_by_class(ue.DirectionalLightComponent)
    c.set_intensity(key_power)
    c.set_light_color(ue.LinearColor(*key, 1))
    c.set_editor_property('light_source_angle', 3.)
    named['StarAmbient'].set_actor_location(ue.Vector(0, 0, 400), False, False)
    named['StarAmbient'].light_component.set_intensity(sky_power)
    c = named['CaveMist'].component
    c.set_fog_density(density)
    c.set_fog_max_opacity(1.)
    c.set_volumetric_fog(name != 'Walker')  # its far limit draws a line across open water
    c.set_editor_property('fog_inscattering_luminance', ue.LinearColor(*fog, 1))
    grade = named['Grade'].get_editor_property('settings')
    for k, v in dict(auto_exposure_bias=bias, color_contrast=ue.Vector4(1.1, 1.1, 1.1, 1)).items():
        grade.set_editor_property('override_' + k, True)
        grade.set_editor_property(k, v)
    named['Grade'].set_editor_property('settings', grade)


def view_only(label):
    """Trace reflections without the screen, so an actor can differ between the world and its mirror image."""
    vol = next(a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG) and a.get_actor_label() == label)
    grade = vol.get_editor_property('settings')
    grade.set_editor_property('override_lumen_reflections_screen_traces', True)
    grade.set_editor_property('lumen_reflections_screen_traces', False)
    vol.set_editor_property('settings', grade)


def ground_z(x, y):
    return bm.shore_height(x, y)


def shore():
    part('SM_BossShoreFar', 'Ground', folder='Stage')
    part('SM_BossShoreNear', 'Ground', folder='Stage')
    for i in range(70):
        x, y = R(-1900, 120), R(-3600, 3600)
        if abs(y) < 420 and x > -1300:
            continue
        size = .1 + .75 * rng.random() ** 2.4
        s.place(rng.choice(S['rock_moss_set_01']), 'rock_moss_set_01', 'Stage', x, y, ground_z(x, y) - 40 * size - 5,
                rot(R(-14, 14), R(-14, 14), R(0, 360)), size)
    piles = {m: [] for m in S['rock_moss_set_02']}
    for _ in range(5200):
        x, y = R(-900, 200), R(-1100, 1100)
        size = .025 + .13 * rng.random() ** 4
        m = rng.choice(S['rock_moss_set_02'])
        piles[m].append(s.transform(m, x, y, ground_z(x, y) - 22 * size - 1, rot(R(-30, 30), R(-30, 30), R(0, 360)), size))
    for m, t in piles.items():
        s.scatter(m, 'Pebble', 'Stage', t)


# ---------------------------------------------------------------- the three
def hidden_but_mirrored(c):
    c.set_editor_property('affect_indirect_lighting_while_hidden', True)
    c.set_visibility(False)


def seen_but_not_mirrored(c):
    c.set_editor_property('visible_in_ray_tracing', False)
    c.set_editor_property('affect_dynamic_indirect_lighting', False)
    c.set_editor_property('affect_distance_field_lighting', False)


def build_walker():
    """Towards +X it exists only in the water. Towards -X it has climbed out, and the water below it is empty."""
    stage('Walker', (.86, .90, 1.), 1.6, rot(0, -30, 90), (.10, .10, .097), .012, .6)
    view_only('Grade')
    for name, mat in (('RobeA', 'Cloth'), ('BoneA', 'Bone'), ('Flame', 'ColdFire'), ('Tassel', 'Tassel')):
        hidden_but_mirrored(part('SM_BossWalker_' + name, mat, 4700, 0))
    for name, mat in (('RobeB', 'Cloth'), ('BoneB', 'Bone'), ('Flame', 'ColdFire'), ('Tassel', 'Tassel')):
        seen_but_not_mirrored(part('SM_BossWalker_' + name, mat, -3300, 0, yaw=180))
    part('SM_BossWalker_Film', 'Film', -3300, 0, yaw=180, shadow=False)
    light(ue.PointLight, 'LanternLight', (-3300 + 190, 0, 1395), (.72, .86, 1.), 110, 3000).set_source_radius(35)
    light(ue.SpotLight, 'RimLight', (-5200, 1500, 2300), (1., .93, .84), 2600, 6000, rot(0, -38, -42)).set_editor_property('outer_cone_angle', 34.)
    # Drowned posts: they do have reflections, which is what makes the missing figure readable
    for i in range(9):
        for side in (-1, 1):
            x, y = 1050 + i * 720 + R(-60, 60), side * (560 + 26 * i) + R(-30, 30)
            if (i, side) in ((1, 1), (4, -1)):
                continue
            s.place(G['SM_BossPost'], 'Stone', 'Stage', x, y, -R(20, 75), rot(R(-7, 7), R(-7, 7), R(0, 90)), 1., 'Post')
    s.place(G['SM_Plinth'], 'Stone', 'Stage', -3300 + 1120, 262, 12, rot(2.5, -3, 24), .72, 'Slab')
    for x, y, k, yaw in ((-2050, -420, .9, 10), (-1650, 640, 1.2, 70), (-2500, 900, .8, 40), (-1500, -760, .7, 120)):
        s.place(G['SM_BlockA'], 'Stone', 'Stage', x, y, -48 * k, rot(R(-12, 12), R(-12, 12), yaw), k * 1.3, 'Block')
    s.cam('Shot_W1_Mirror', (0, 0, 320), (4700, 0, -560), 23)
    s.cam('Shot_W2_Risen', (-650, -200, 175), (-3300, 70, 860), 17)


def build_bearer():
    """Half out of the water, ruins on its back, looking at the shore."""
    stage('Bearer', (1., .88, .64), 3.4, rot(0, -27, 52), (.060, .072, .046), .045, 1.1, 2.)
    shore()
    ox, oy, yaw = 2050, 420, 20.
    c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def world(p):
        return ox + p[0] * c - p[1] * d, oy + p[0] * d + p[1] * c, p[2]

    part('SM_BossBearer_Body', 'Hide', ox, oy, 0, yaw)
    for i in range(4):
        part('SM_BossBearer_Leg%d' % i, 'Hide', ox, oy, 0, yaw)
    part('SM_BossBearer_Eyes', 'BearerEye', ox, oy, 0, yaw, shadow=False)

    line = bm.curve(bm.SPINE, 440)

    def back(x, ang):
        """Point on the body: ang 90 is the ridge, 0 and 180 are the flanks."""
        px, py, pz, w, h = min(line, key=lambda p: abs(p[0] - x))
        a = math.radians(ang)
        q = (abs(math.cos(a)) ** 2.5 + abs(math.sin(a)) ** 2.5) ** -.4
        return world((px, py + w * q * math.cos(a), pz + h * q * math.sin(a)))

    # A row of leaning columns has grown into its spine
    for x, ang, kind, size, tip, turn in ((1180, 92, 'SM_ColumnBrokenB', .62, 13, 200), (1520, 84, 'SM_ColumnBrokenA', .55, 9, 170),
                                          (1950, 96, 'SM_ColumnBrokenA', .66, 11, 30), (2380, 86, 'SM_ColumnBrokenB', .95, 14, 340),
                                          (2720, 98, 'SM_ColumnBrokenA', .48, 16, 10), (3120, 88, 'SM_ColumnBrokenB', .6, 19, 350)):
        x, y, z = back(x, ang)
        s.place(G[kind], 'Stone', 'Boss', x, y, z - 130 * size, rot(R(-6, 6), tip * math.cos(math.radians(turn)), turn), size, 'SpineColumn')
    for _ in range(64):
        x = 620 + 2900 * rng.random()
        px, py, pz = back(x, rng.gauss(90, 30))
        size = R(.25, .95) if x > 900 else R(.12, .35)
        s.place(rng.choice(S['rock_moss_set_01']), 'rock_moss_set_01', 'Boss', px, py, pz - 70 * size, rot(R(-25, 25), R(-25, 25), R(0, 360)), size,
                'BackRock')
    for _ in range(26):
        px, py, pz = back(1000 + 2500 * rng.random(), rng.gauss(90, 34))
        s.place(G[rng.choice(('SM_BlockA', 'SM_BlockB', 'SM_BlockC'))], 'Stone', 'Boss', px, py, pz - 20, rot(R(-35, 35), R(-35, 35), R(0, 360)),
                R(.9, 1.7), 'BackBlock')
    for scan, mat, count, lo, hi in (('fern_02', 'Fern', 210, .9, 2.1), ('grass_bermuda_01', 'Grass', 5200, 2.4, 5.)):
        meshes = [m for m in S[scan] if not any(k in m.get_name() for k in ('dead', 'seedling', 'single'))]
        t = {m: [] for m in meshes}
        for _ in range(count):
            px, py, pz = back(520 + 3300 * rng.random(), rng.gauss(90, 24))
            m = rng.choice(meshes)
            t[m].append(s.transform(m, px, py, pz - 4, rot(R(-20, 20), R(-20, 20), R(0, 360)), R(lo, hi)))
        for m, places in t.items():
            if places:
                s.scatter(m, mat, 'Boss', places)
    light(ue.PointLight, 'BellyGlow', world((900, 40, 60)), (.40, 1., .34), 25, 1800)
    lamp = light(ue.SpotLight, 'BackLight', (6200, 3300, 3200), (1., .86, .56), 9000, 9000, rot(0, -26, -142))
    lamp.set_editor_property('outer_cone_angle', 32.)
    lamp.set_editor_property('specular_scale', 0.)
    ridge()
    s.cam('Shot_B1_Face', (-560, -200, ground_z(-560, -200) + 150), (2300, 560, 470), 17)
    s.cam('Shot_B2_Side', (-250, -2450, 520), (3500, 700, 420), 17)


def ridge():
    """A low far shore, lost in the mist: overlapping scans, sunk deep so that their cut edges stay under water."""
    for i in range(22):
        t = math.radians(-75 + 150 * i / 21.)
        d = R(17000, 21000)
        s.place(S['mountainside'][0], 'mountainside', 'Stage', d * math.cos(t), d * math.sin(t), -R(5000, 6400),
                rot(R(-8, 8), R(-10, 10), math.degrees(t) + 90 + R(-25, 25)), R(7., 10.), 'FarShore')


def build_weaver():
    """The ceiling itself: a black net full of eyes, with a spindle hanging down over the water."""
    stage('Weaver', (.66, .78, 1.), .7, rot(0, -50, 35), (.020, .024, .031), .016, 1.5)
    shore()
    part('SM_BossWeaver_Net', 'Web', shadow=False)
    part('SM_BossWeaver_Core', 'Cloth')
    part('SM_BossWeaver_Eyes', 'WeaverEye', shadow=False)
    part('SM_BossWeaver_Heart', 'WeaverEye', shadow=False)
    part('SM_BossWeaver_Threads', 'Thread', shadow=False)
    x, y, z = bm.CORE
    light(ue.PointLight, 'HeartLight', (x - 190, y, z - 60), (.66, .84, 1.), 45, 4200).set_source_radius(70)
    light(ue.PointLight, 'NetLight', (x + 500, y, 2150), (.55, .70, 1.), 260, 3600).set_source_radius(120)
    for _ in range(9):
        px, py = R(700, 5200), rng.choice((-1, 1)) * R(700, 2600)
        s.place(G['SM_BossPost'], 'Stone', 'Stage', px, py, -R(30, 120), rot(R(-12, 12), R(-12, 12), R(0, 90)), R(1., 1.7), 'Post')
    ridge()
    s.cam('Shot_N1_Ceiling', (-560, 0, ground_z(-560, 0) + 165), (2500, 0, 1080), 14)
    s.cam('Shot_N2_Heart', (1150, -420, 620), (2500, 0, 1420), 26)


b.M = s.M = M = {}
G = s.G = s.import_generated()
S = s.S = s.load_scans()
M.update(build_materials())
missing = [k for k, v in M.items() if not v]
if missing:
    raise RuntimeError('materials missing: %s' % missing)
only = os.environ.get('SIOFRA_BOSS', '').lower()
for title, build in (('Walker', build_walker), ('Bearer', build_bearer), ('Weaver', build_weaver)):
    if only and only != title.lower():
        continue
    rng = s.rng = random.Random(3301)
    R = s.R = rng.uniform
    b.MAP = '/Game/Maps/L_Boss_' + title
    b.open_level()
    build()
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + b.MAP)
    ue.log('SIOFRA %s stage saved, actors: %d' % (title, len(actors.get_all_level_actors())))
ue.log('SIOFRA boss saved')
