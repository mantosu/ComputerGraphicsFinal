"""Build L_SiofraStag: the finished river slice with Shadow Stag standing and walking in its shallows. Run inside Unreal Editor 5.6.

Opens L_SiofraSlice, adds the animal and saves under another name, so the slice itself stays as it was.
A test of the rig: the stag still wears the colours it was made with.
"""
import functools
import json
import math
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_blockout as b  # noqa: E402
import build_slice as s  # noqa: E402
import import_stag as i  # noqa: E402
import slice_mesh as g  # noqa: E402

SLICE, STAGE = '/Game/Maps/L_SiofraSlice', '/Game/Maps/L_SiofraStag'
SAVED = ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())
assets, actors, rot, V = b.assets, b.actors, s.rot, ue.Vector
FPS = 30
TALL = 2.7          # 4 m to the top of the hump, 6 m to the tips of the antlers
STAND, WALK = 150, 180  # frames
END = STAND + WALK
AXIS = lambda x: s.shore_y(x) - 190.  # the shelf under the bank, about a hand deep


def hide_material():
    m = b.new_material('M_StagHide')
    m.set_editor_property('used_with_skeletal_mesh', True)
    t = i.textures()
    uv = s.node(m, 'TextureCoordinate')
    s.out(s.sample(m, t['basecolor'], uv), 'MP_BASE_COLOR')
    s.out(s.sample(m, t['normal'], uv, 'NORMAL'), 'MP_NORMAL')
    for key, pin in (('roughness', 'MP_ROUGHNESS'), ('metallic', 'MP_METALLIC')):
        s.out(s.custom(m, 'return T.r;', {'T': s.sample(m, t[key], uv, 'MASKS')}, scalar=True), pin)
    return s.finish(m)


def stag(mesh, name, at, yaw):
    a = b.register(actors.spawn_actor_from_class(ue.SkeletalMeshActor, V(*at), rot(0, 0, yaw)), name, 'Stag')
    a.set_actor_scale3d(V(TALL, TALL, TALL))
    c = a.skeletal_mesh_component
    c.set_skinned_asset_and_update(mesh)
    c.set_material(0, HIDE)
    c.set_editor_property('bounds_scale', 1.6)
    c.set_editor_property('visibility_based_anim_tick_option', ue.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    return a


def section(track, lo, hi):
    x = track.add_section()
    x.set_range(lo, hi)
    return x


def play(q, actor, clip, lo, hi, path=None, skip=0.):
    """The clip from lo to hi, without its first `skip` seconds, and the animal only there in that time; path: (frame, x, y, z, yaw)."""
    who = q.add_possessable(actor)
    part = section(who.add_track(ue.MovieSceneSkeletalAnimationTrack), lo, hi)
    p = part.get_editor_property('params')
    p.set_editor_property('animation', clip)
    ticks = q.get_tick_resolution()
    p.set_editor_property('start_frame_offset', ue.FrameNumber(int(skip * ticks.numerator / ticks.denominator)))
    part.set_editor_property('params', p)
    seen = section(who.add_track(ue.MovieSceneVisibilityTrack), 0, END).get_all_channels()[0]
    for f, v in ([(0, False)] if lo else []) + [(lo, True)] + ([(hi, False)] if hi < END else []):
        seen.add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE)
    if path:
        move = section(who.add_track(ue.MovieScene3DTransformTrack), 0, END).get_all_channels()
        for f, x, y, z, yaw in path:
            for j, v in ((0, x), (1, y), (2, z), (5, yaw)):
                move[j].add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE, ue.MovieSceneKeyInterpolation.LINEAR)
        for j in (6, 7, 8):
            move[j].add_key(ue.FrameNumber(0), TALL, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE)


def camera(q, cuts, name, eye, aim, focal, lo, hi):
    """aim: (frame, target)"""
    s.cam(name, eye, aim[0][1], focal)
    a = [x for x in actors.get_all_level_actors() if x.get_actor_label() == name][0]
    c = a.get_cine_camera_component()
    plate = c.get_editor_property('filmback')
    plate.set_editor_property('sensor_width', 36.)
    plate.set_editor_property('sensor_height', 20.25)
    c.set_editor_property('filmback', plate)
    who = q.add_possessable(a)
    move = section(who.add_track(ue.MovieScene3DTransformTrack), lo, hi).get_all_channels()
    for f, to in aim:
        r = ue.MathLibrary.find_look_at_rotation(V(*eye), V(*to))
        for j, v in enumerate(tuple(eye) + (r.roll, r.pitch, r.yaw)):
            move[j].add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE, ue.MovieSceneKeyInterpolation.LINEAR)
    section(cuts, lo, hi).set_camera_binding_id(q.get_binding_id(who))


@functools.cache
def speed():
    """cm a second of the recorded walk, at the size and pace it has here."""
    with open(SAVED + 'Stag/clips.json') as f:
        c = json.load(f)['clips']['Walk_RM']
    return math.dist(c['frames'][0][0][:3], c['frames'][-1][0][:3]) / c['seconds'] * TALL * i.RATE


def bed(x):
    return max(g.ground(x + dx, AXIS(x) + dy) for dx in (-90, 0, 90) for dy in (-40, 0, 40))


def build_sequence(mesh, clips):
    def clip(name):
        return next(a for n, a in clips.items() if n == name or n.endswith('_' + name))
    path = i.HOME + '/LS_Stag'
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    q = b.tools.create_asset('LS_Stag', i.HOME, ue.LevelSequence, ue.LevelSequenceFactoryNew())
    q.set_display_rate(ue.FrameRate(FPS, 1))
    q.set_playback_start(0)
    q.set_playback_end(END)
    cuts = q.add_track(ue.MovieSceneCameraCutTrack)

    # It stands and looks around, turned a little towards the visitor
    x = 10000.
    at = (x, AXIS(x), bed(x))
    play(q, stag(mesh, 'StagStands', at, 104.), clip('IdleLookAround'), 0, STAND, skip=3.6)  # before that it sniffs the ground
    camera(q, cuts, 'Cine_1_Stands', (x - 640., AXIS(x) - 900., 95.), [(0, (x - 40., AXIS(x) + 20., 215.))], 34., 0, STAND)

    # It walks towards us along the shelf, seen from the river
    v = speed()
    start = 10950.
    steps = []
    for f in range(0, WALK + 1, 5):
        x = start - v * f / FPS
        yaw = 90. + math.degrees(math.atan2(-(AXIS(x - 60) - AXIS(x + 60)), 120.)) * -1
        steps.append((STAND + f, x, AXIS(x), bed(x), yaw))
    ue.log('SIOFRA the stag walks %.0f cm a second, from %s to %s' % (v, steps[0], steps[-1]))
    # Shorelines wander; the animal follows their mean
    k = 6
    smooth = []
    for n, r in enumerate(steps):
        near = steps[max(0, n - k):n + k + 1]
        smooth.append((r[0], r[1]) + tuple(sum(o[j] for o in near) / len(near) for j in (2, 3, 4)))
    play(q, stag(mesh, 'StagWalks', smooth[0][1:4], smooth[0][4]), clip('Walk'), STAND, END, smooth)
    middle = smooth[len(smooth) // 2]
    eye = (middle[1] - 260., middle[2] - 1050., 80.)
    camera(q, cuts, 'Cine_2_Walks', eye, [(f, (x + 60. * (1 - 2. * n / (len(smooth) - 1)), y, 200.)) for n, (f, x, y, _, _) in enumerate(smooth)], 26., STAND, END)
    assets.save_loaded_asset(q, False)


def build_preset(film='Stag', samples=1, size=(1280, 720), only=None, name=None):
    """only: (first frame, how many); written as png then, to look at them closely. name: of the preset and its folder, if not the film's"""
    film = name or film
    path = i.HOME + '/MRQ_' + film
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    c = b.tools.create_asset('MRQ_' + film, i.HOME, ue.MoviePipelinePrimaryConfig, ue.MoviePipelinePrimaryConfigFactory())
    o = c.find_or_add_setting_by_class(ue.MoviePipelineOutputSetting)
    o.output_directory = ue.DirectoryPath(SAVED + 'Movie/' + film)
    o.file_name_format = 'f.{frame_number}'
    o.output_resolution = ue.IntPoint(*size)
    o.zero_pad_frame_numbers = 4
    if only:
        o.use_custom_playback_range, o.custom_start_frame, o.custom_end_frame = True, only[0], only[0] + only[1]
    picture = ue.MoviePipelineImageSequenceOutput_PNG if only else ue.MoviePipelineImageSequenceOutput_JPG
    for kind in (ue.MoviePipelineDeferredPassBase, picture, ue.MoviePipelineGameOverrideSetting):
        c.find_or_add_setting_by_class(kind)
    more = c.find_or_add_setting_by_class(ue.MoviePipelineConsoleVariableSetting)
    for k, v in {'r.Lumen.SampleFog': 1., 'r.Lumen.Reflections.DownsampleFactor': 1., 'r.Lumen.Reflections.ScreenTraces': 0., 'r.RayTracing.Culling': 0.,
                 'r.SkinCache.SceneMemoryLimitInMB': 1500.,  # its coat alone has 900 000 triangles
                 'r.ScreenPercentage': 100., 'r.MaxAnisotropy': 16., 'r.Tonemapper.Sharpen': .35,  # sharp, also where one looks along the ground
                 'r.Lumen.ScreenProbeGather.DownsampleFactor': 8., 'r.Shadow.Virtual.SMRT.RayCountDirectional': 16.}.items():  # less grain
        more.add_or_update_console_variable(k, v)
    aa = c.find_or_add_setting_by_class(ue.MoviePipelineAntiAliasingSetting)
    aa.spatial_sample_count, aa.temporal_sample_count, aa.engine_warm_up_count, aa.render_warm_up_count = 1, samples, 4, 48
    # Several samples to a frame must not reach back across a cut, or the first frame of a shot shows the last animal as a ghost
    c.find_or_add_setting_by_class(ue.MoviePipelineCameraSetting).shutter_timing = ue.MoviePipelineShutterTiming.FRAME_OPEN
    assets.save_loaded_asset(c, False)


def main():
    global HIDE
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)

    def only_here():
        """Once this script saved over the slice: without a window, saving under a new name leaves the old level open."""
        name = world.get_editor_world().get_path_name()
        if not name.startswith(STAGE + '.'):
            raise RuntimeError('the open level is %s, nothing saved' % name)
    HIDE = hide_material()
    mesh, clips = i.rig()
    if not assets.does_asset_exist(STAGE):
        if not b.levels.load_level(SLICE):
            raise RuntimeError('level missing: ' + SLICE)
        if not ue.EditorLoadingAndSavingUtils.save_map(world.get_editor_world(), STAGE):
            raise RuntimeError('cannot save ' + STAGE)
    if not b.levels.load_level(STAGE):
        raise RuntimeError('level missing: ' + STAGE)
    only_here()
    for a in actors.get_all_level_actors():
        if a.actor_has_tag(b.TAG) and (a.get_actor_label().startswith(('Shot_', 'Cine_')) or str(a.get_folder_path()) == 'Siofra/Stag'):
            actors.destroy_actor(a)
    build_sequence(mesh, clips)
    build_preset()
    only_here()
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + STAGE)
    ue.log('SIOFRA stag saved, actors: %d, level %s' % (len(actors.get_all_level_actors()), world.get_editor_world().get_path_name()))


if __name__ == '__main__':
    main()
