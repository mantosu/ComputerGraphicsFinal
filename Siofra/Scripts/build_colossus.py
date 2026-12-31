"""Build L_SiofraBoss: the finished river slice with the beam carrier standing at the cleft. Run inside Unreal Editor 5.6.

Opens L_SiofraSlice, adds the figure and saves under another name, so the slice itself stays as it was.
"""
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_blockout as b  # noqa: E402
import build_slice as s  # noqa: E402
import colossus_mesh as cm  # noqa: E402
import slice_mesh as g  # noqa: E402

SLICE, STAGE = '/Game/Maps/L_SiofraSlice', '/Game/Maps/L_SiofraBoss'
assets, actors, rot = b.assets, b.actors, s.rot
rng = s.rng = random.Random(5120)
R = s.R = rng.uniform

FOOT, YAW = (16150., -2250.), 155.  # in the water in front of the cleft, turned towards the paved way
C, D = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))


def world(p):
    return FOOT[0] + p[0] * C - p[1] * D, FOOT[1] + p[0] * D + p[1] * C, p[2]


def inner_sky_material():
    """The night sky inside the stone: far away behind every crack, brighter than the one overhead."""
    m = b.new_material('M_CarrierSky', unlit=True, two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    s.out(s.custom(m, """
struct F {
  float h(float3 p){ return frac(sin(dot(p,float3(127.1,311.7,74.7)))*43758.5453); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ float s=0,a=.5; for(int k=0;k<5;k++){ s+=a*n(p); p=p*2.03+7.1; a*=.5; } return s; }
} f;
float3 q=P-normalize(V)*420.;
q.z-=T*9.;
float cloud=smoothstep(.44,.80,f.fbm(q/150.+f.fbm(q/80.)*.8));
float3 col=float3(.004,.012,.034)+cloud*lerp(float3(.06,.06,.32),float3(.02,.34,.48),smoothstep(.35,.62,f.fbm(q/190.+3.)))*.9;
for(int k=0;k<3;k++){
  float s=26.+k*17.;
  float3 c=floor(q/s), o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float r=length(frac(q/s)-o)*s;
  col+=step(.7,f.h(c+53.))*exp(-r*r/3.)*float3(.7,.9,1.)*(1.+7.*pow(f.h(c+97.),5.));
}
return col*1.7;
""", {'P': s.node(m, 'WorldPosition'), 'V': s.node(m, 'CameraVectorWS'), 'T': s.node(m, 'Time')}), 'MP_EMISSIVE_COLOR')
    return s.finish(m)


def part(name, mat, at=(0, 0, 0), shadow=True):
    x, y, z = world(at)
    a = actors.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(x, y, z), rot(0, 0, YAW))
    c = a.static_mesh_component
    c.set_static_mesh(s.G[name])
    c.set_material(0, s.M[mat])
    c.set_cast_shadow(shadow)
    return b.register(a, name, 'Boss')


def glow(at, power, radius):
    a = b.register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(*world(at))), 'InnerLight', 'Boss')
    c = a.point_light_component
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(power)
    c.set_light_color(ue.LinearColor(.20, .62, 1, 1))
    c.set_attenuation_radius(radius)
    c.set_source_radius(20)
    c.set_editor_property('specular_scale', 0.)
    c.set_editor_property('volumetric_scattering_intensity', 1.5)


def build_carrier():
    for name in ('Torso', 'Head', 'ArmL', 'ArmR'):
        part('SM_Carrier' + name, 'Carrier')
    part('SM_CarrierCore', 'CarrierSky', shadow=False)  # the lights sit inside it

    # The beam it still carries used to be wedged in the cleft
    x, y, z = cm.YOKE
    beam = part('SM_CarrierBeam', 'Stone', (x, y, z - 85))
    beam.set_actor_rotation(ue.MathLibrary.compose_rotators(rot(1.5, 0, 90), rot(0, 0, YAW)), False)

    # Below the belt it is still a pillar, snapped off its foot and dragged along
    r = ue.MathLibrary.compose_rotators(rot(0, -12, 0), rot(0, 0, YAW))
    r = ue.MathLibrary.compose_rotators(rot(0, 0, 60), r)  # turns the snapped top so that it dips on the side facing the bank
    s.place(s.G['SM_Drum'], 'Stone', 'Boss', *world((-45, 0, -222)), r, 1., 'PillarStump')
    hand = world((520, -552, 0))
    s.place(s.G['SM_PavingA'], 'Stone', 'Boss', hand[0], hand[1], -34, rot(2, -2, YAW + 8), 1.15, 'HandSlab')

    # Lamps inside the figure: the sky casts no shadow, the stone does, so light only gets out where the stone is broken
    for at, power, radius in ((cm.T.world((0, 0, -80)), 34, 900), (cm.T.world((10, -200, 440)), 22, 600), (cm.T.world((10, 200, 440)), 22, 600),
                              (cm.H.world((10, 20, 15)), 16, 600), (cm.T.world((25, 40, 165)), 26, 700), (cm.H.world((-30, 0, -140)), 14, 500),
                              (cm.ELBOW[1], 12, 450), (cm.ELBOW[-1], 12, 450)):
        glow(at, power, radius)
    # Starlight from high on the river side, so the carving reads in the shade of the cliff
    at, aim = ue.Vector(14350, -3150, 1900),ue.Vector(*world((120, 0, 760)))
    lamp = b.register(actors.spawn_actor_from_class(ue.SpotLight, at, ue.MathLibrary.find_look_at_rotation(at, aim)), 'CarrierFill', 'Boss')
    c = lamp.spot_light_component
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(1000)
    c.set_light_color(ue.LinearColor(.50, .70, 1, 1))
    c.set_attenuation_radius(4200)
    c.set_editor_property('inner_cone_angle', 9.)
    c.set_editor_property('outer_cone_angle', 21.)
    c.set_source_radius(120)
    c.set_editor_property('specular_scale', 0.)
    c.set_editor_property('volumetric_scattering_intensity', 0.)

    # Chips that never finished falling: they climb, like the water at the cleft
    chips = {n: [] for n in ('SM_BlockB', 'SM_BlockC')}
    for centre, spread, count in ((cm.H.world((60, 120, 90)), 95, 26), (cm.T.world((120, 210, 170)), 90, 20), (cm.SHOULDER[1], 170, 16), ((90, 0, 330), 220, 26)):
        for _ in range(count):
            p = [centre[k] + rng.gauss(0, spread) for k in range(3)]
            p[2] += abs(rng.gauss(0, spread * 1.6))
            name = rng.choice(sorted(chips))
            chips[name].append(s.transform(s.G[name], *world(p), rot(R(0, 360), R(-80, 80), R(0, 360)), .05 + .34 * rng.random() ** 3))
    for name, t in chips.items():
        s.scatter(s.G[name], 'Stone', 'Boss', t)
    motes = []
    for _ in range(150):
        k = R(.010, .028)
        motes.append(ue.Transform(ue.Vector(*world((R(-150, 480), rng.gauss(0, 330), 1350 * rng.random() ** 1.3))), rot(), ue.Vector(k, k, k * R(1, 2.2))))
    s.scatter(b.SHAPES['Sphere'], 'Mote', 'Boss', motes, shadow=False)


def main():
    if not b.levels.load_level(SLICE):
        raise RuntimeError('level missing: ' + SLICE)
    s.G = s.import_generated()
    b.M = s.M = {'Stone': ue.load_asset('/Game/Slice/Materials/MI_Stone'), 'Mote': ue.load_asset('/Game/Slice/Materials/M_Mote'),
                 'Carrier': s.cleft_material('M_CarrierStone', (3.6, 1.3), 1.25, .5, .5, .65, .85, (.64, .86, 1.08)), 'CarrierSky': inner_sky_material()}
    for a in actors.get_all_level_actors():
        if a.actor_has_tag(b.TAG) and (a.get_actor_label() in ('WedgedLintel', 'SunkenLintel') or a.get_actor_label().startswith('Shot_')):
            actors.destroy_actor(a)
    build_carrier()

    def eye(x, off, up=165):
        y = s.shore_y(x) + off
        return x, y, g.ground(x, y) + up

    s.cam('Shot_K1_Carrier', eye(14480, 260), (16080, -2120, 690), 17)
    s.cam('Shot_K2_Far', eye(13000, 1150), (16300, -1750, 700), 20)
    s.cam('Shot_K3_Face', eye(14850, 60, 190), world((330, 0, 920)), 30)
    if assets.does_asset_exist(STAGE):
        assets.delete_asset(STAGE)
    if not ue.EditorLoadingAndSavingUtils.save_map(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(), STAGE):
        raise RuntimeError('cannot save ' + STAGE)
    ue.log('SIOFRA colossus saved, actors: %d' % len(actors.get_all_level_actors()))


main()
