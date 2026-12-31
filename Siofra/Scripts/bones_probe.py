"""Where the joints of Aldreth sit at rest and how deep its belly hangs, in drake units (12 m each): python bones_probe.py"""
import twin_mesh as tm
import twin_rig as tr
import wing_mesh as wm

if __name__ == '__main__':
    rest = tr.lite_rest()
    bones, pts = rest[0], rest[1]
    for name in sorted(bones):
        print('%-14s %s' % (name, ' '.join('%6.2f' % v for v in bones[name][0])))
    print('belly: x, lowest z, half width at that height')
    for k in range(-20, 14):
        x = k / 10.
        near = [p for p in pts if abs(p[0] - x) < .06 and abs(p[1]) < .16]
        if near:
            low = min(p[2] for p in near)
            print('%5.1f %5.2f' % (x, low), end='   ')
    print()
    print('tail thickness by joint')
    for k, b in enumerate(tr.TAIL):
        if b in bones:
            c = bones[b][0]
            near = [p for p in pts if abs(p[0] - c[0]) < .08 and abs(p[1] - c[1]) < .5 and p[0] < -1.]
            print(b, 'lowest %.2f' % min((p[2] for p in near), default=0.), end='   ')
    print()
    for which in 'ABC':
        c = tr.chain(which)
        print(which, 'root', ['%.2f' % v for v in c[0][1]], 'skull', ['%.2f' % v for v in c[-1][1]])
    f = tm.bender('A')
    for p in ((14.6, .37, 16.2), (17.5, .37, 17.), (11., .37, 15.5), (14.6, .37, 21.)):
        print('head point', p, ['%.2f' % v for v in f(p)])
    print('wing', {j: ['%.2f' % v for v in m[1]] for j, m in wm.bones(wm.REST).items() if j.endswith('.L')})
