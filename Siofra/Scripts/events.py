"""What strikes the water, and when, in the waking of Aldreth: shared by build_cine.py, which shows it, and sound.py, which makes it heard.

Everything is (second, x, y, strength) on the stage. A strength of 1 is a foot of the beast; its trunk, when it falls, is worth about 2 along its whole length.
"""
import aldreth_cue as cue
import views


def crash():
    """The fall: trunk, heads, wings and tail, each at its own moment."""
    return [(t,) + views.stage((x, y, 0.))[:2] + (hard,) for t, x, y, hard in views.points()['crash']]


def blows():
    """What throws water up."""
    return crash() + [(t, x, y, .55 * k) for t, x, y, k in views.steps()]


def rings():
    """What sends rings over the mirror."""
    x, y, _ = views.stage((-.1, 0., 0.))
    whole = [(cue.HIT, x, y, 2.2), (cue.HIT + .28, x + 500., y - 700., 1.3), (cue.HIT + .55, x - 900., y + 600., 1.1)]
    parts = [b for b in crash() if b[0] > cue.HIT + .2]
    return whole + parts + list(cue.DRIPS) + views.footfalls() + wake()


def wake():
    """Where the tail touches the water while it is trailed."""
    t, res = cue.start('Tail') - 2., []
    while t < cue.stop('Tail'):
        x, y, z = views.stage(views.spot('tailtip', t))
        if z < 120.:
            res.append((t, x, y, .11))
        t += .9
    return res


if __name__ == '__main__':
    print('lets go %.2f, strikes %.2f' % (cue.FALLS, cue.HIT))
    for b in crash():
        print('%6.2f  %6.0f %6.0f  %.2f' % b)
    print('%d rings on the water' % len(rings()))
