"""Makes the marsh of the film a place one can walk and fight in. Run inside Unreal Editor 5.6, after build_ancestor.py: ue_tool.ps1 marsh_around.py -Marker 'SIOFRA marsh can be walked'

The film looks one way only, so there was nothing behind it and to its sides. Here clumps of fern and grass and the teeth of the roof go on all round. All of it carries the tag AfterFilm and stays
hidden until the film lets go (SiofraJourney.cpp), so no picture of the film changes; and none of it stands where the last lens of the film looks, or it would spring up before one's eyes.
Then settles what stops a foot there. Touches L_SiofraAncestor and nothing else; run again, it takes away what it had put there.
"""
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_ancestor as a  # noqa: E402
import build_journey as j  # noqa: E402

b, s, mm = a.b, a.s, a.mm
LEVEL = 'L_SiofraAncestor'
b.TAG = 'siofra_marsh_around'  # not that of build_ancestor.py, which clears away only its own
rng = random.Random(1231)
R = rng.uniform
FIELD = (-900, 3300, -1800, 1800)  # where one may walk: AllPlaces() in SiofraJourney.cpp
LAST = (420, 14, 3, 45)            # the last lens of the film: where it is, which way it looks, how far to each side (its picture ends at 33 degrees)


def filmed(x, y):
    """Where build_ancestor.py has planted already, or where one would see it appear."""
    off = (math.degrees(math.atan2(y - LAST[1], x - LAST[0])) - LAST[2] + 180) % 360 - 180
    return (x > -500 and abs(y) < 700 + .62 * (x + 640)) or abs(off) < LAST[3]


def plants():
    heads = []
    while len(heads) < 300:
        x, y = R(-2900, 5200), R(-4300, 4300)
        inside = FIELD[0] < x < FIELD[1] and FIELD[2] < y < FIELD[3]
        if filmed(x, y) or math.hypot(x - mm.STAND[0], y - mm.STAND[1]) < 420 or mm.bed(x, y, False) < 2 or (inside and rng.random() < .55):
            continue  # thinner where one fights, thicker beyond
        heads.append((x, y, R(.7, 1.5) * (1. if inside else 1.35)))
    ferns, blades, stones = ({m: [] for m in s.S[k]} for k in ('fern_02', 'grass_bermuda_01', 'rock_moss_set_01'))
    blades = {m: [] for m in blades if not any(k in m.get_name() for k in ('dead', 'seedling', 'single'))}
    for x, y, k in heads:
        for _ in range(rng.randint(3, 8)):
            px, py = x + rng.gauss(0, 55 * k), y + rng.gauss(0, 55 * k)
            m = rng.choice(list(ferns))
            ferns[m].append(s.transform(m, px, py, mm.bed(px, py) - 3, s.rot(R(-14, 14), R(-14, 14), R(0, 360)), R(.8, 1.7) * k))
        for _ in range(60):
            px, py = x + rng.gauss(0, 95 * k), y + rng.gauss(0, 95 * k)
            if mm.bed(px, py) > 1.5:
                m = rng.choice(list(blades))
                blades[m].append(s.transform(m, px, py, mm.bed(px, py) - 1.5, s.rot(R(-16, 16), R(-16, 16), R(0, 360)), R(2.2, 5.)))
        if rng.random() < .4:
            m, size = rng.choice(list(stones)), R(.15, .38) * min(k, 1.3)
            stones[m].append(s.transform(m, x, y, mm.bed(x, y) - 40 * size, s.rot(R(-20, 20), R(-20, 20), R(0, 360)), size))
    for kind, mat in ((ferns, 'Fern'), (blades, 'Grass'), (stones, 'rock_moss_set_01')):
        for mesh, rows in kind.items():
            if rows:
                s.scatter(mesh, mat, 'Around', rows)


def teeth():
    """As in build_marsh(): in groups, their roots lost in the murk."""
    middle = (FIELD[0] + FIELD[1]) / 2, 0.
    groups = [(R(3000, 7600), R(48, 312)) for _ in range(30)]
    for _ in range(90):
        d, turn = rng.choice(groups)
        d, turn = max(2800., d + rng.gauss(0, 260)), math.radians(turn + rng.gauss(0, 2.6))
        x, y = middle[0] + d * math.cos(turn), d * math.sin(turn)
        if filmed(x, y):
            continue
        root, end = 900 + 1.05 * d, d * R(.24, .46)
        mesh = s.G[rng.choice(('SM_ToothA', 'SM_ToothB', 'SM_ToothC'))]
        k = (root - end) / mesh.get_bounding_box().max.z
        g = s.place(mesh, 'Tooth', 'Around', x, y, root, s.rot(180 + R(-2, 2), R(-2, 2), R(0, 360)), k, 'Tooth')
        g.set_actor_scale3d(ue.Vector(k * .62, k * .62, k))
        g.static_mesh_component.set_editor_property('disallow_nanite', True)  # it cannot draw see-through materials


def main():
    s.G = {n: s.first_mesh(s.MESHES + '/' + n) for n in ('SM_ToothA', 'SM_ToothB', 'SM_ToothC')}
    s.S = s.load_scans()
    a.sky()  # the horizon behind the film, see Round there
    b.M = s.M = dict({k: ue.load_asset(a.SLICE_MATS + name) for k, name in dict(Fern='M_Fern', Grass='M_Grass', rock_moss_set_01='MI_rock_moss_set_01').items()}, Tooth=a.tooth())
    missing = [k for k, v in list(s.G.items()) + list(s.M.items()) if not v] + [k for k in ('fern_02', 'grass_bermuda_01', 'rock_moss_set_01') if not s.S[k]]
    if missing:
        raise RuntimeError('missing: %s' % missing)
    if not b.levels.load_level('/Game/Maps/' + LEVEL):
        raise RuntimeError('level missing: ' + LEVEL)
    name = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world().get_path_name()
    if not name.startswith('/Game/Maps/%s.' % LEVEL):
        raise RuntimeError('the open level is %s, nothing saved' % name)
    for old in b.actors.get_all_level_actors():
        if old.actor_has_tag(b.TAG):
            b.actors.destroy_actor(old)
    plants()
    teeth()
    mine = [g for g in b.actors.get_all_level_actors() if g.actor_has_tag(b.TAG)]
    for g in mine:
        g.tags = [ue.Name(b.TAG), ue.Name('AfterFilm')]
        g.set_actor_hidden_in_game(True)
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + LEVEL)
    ue.log('SIOFRA round the marsh: %d actors' % len(mine))
    j.settle(LEVEL, set())
    ue.log('SIOFRA marsh can be walked')


if __name__ == '__main__':
    main()
