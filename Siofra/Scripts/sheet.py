"""Rendered frames side by side: python sheet.py Draft|Final 2 5.5 9 ...  writes Saved/DragonCheck/sheet.png, read from left to right.

A name=... among the numbers changes the name of the picture, wide=2 the number of columns.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAVED = os.path.join(os.path.dirname(HERE), 'Saved')


def main(kind, *words):
    more = dict(w.split('=') for w in words if '=' in w)
    times = [float(w) for w in words if '=' not in w]
    wide = int(more.get('wide', 3))
    ext, size = ('png', 960) if kind == 'Final' else ('jpeg', 640)
    if wide > 2 and kind == 'Final':
        size = 640
    args = []
    for t in times:
        args += ['-i', os.path.join(SAVED, 'Movie', kind, 'f.%04d.%s' % (int(round(t * 30)), ext))]
    rows = -(-len(times) // wide)
    chain = ''.join('[%d:v]scale=%d:-1,format=rgb24,setsar=1[v%d];' % (i, size, i) for i in range(len(times)))
    chain += ''.join('[v%d]' % i for i in range(len(times))) + 'concat=n=%d:v=1,tile=%dx%d:padding=6:color=gray' % (len(times), wide, rows)
    out = os.path.join(SAVED, 'DragonCheck', more.get('name', 'sheet') + '.png')
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error'] + args + ['-filter_complex', chain, '-frames:v', '1', out], check=True, timeout=60)
    print(os.path.normpath(out), ' '.join('%g' % t for t in times))


if __name__ == '__main__':
    main(*sys.argv[1:])
