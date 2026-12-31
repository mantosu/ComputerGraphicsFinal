"""Pictures of walk_alone.ps1 side by side, read from left to right: python journey_sheet.py first last [columns] [width of one] [folder in Saved/Journey]

Writes Saved/Journey/show/sheet.jpg.
"""
import glob
import os
import subprocess
import sys

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Saved', 'Journey'))


def main(first, last, across=4, wide=640, folder='.'):
    first, last, across, wide = int(first), int(last), int(across), int(wide)
    found = [p for p in sorted(glob.glob(HERE + '/' + folder + '/[0-9][0-9]_*.png')) if first <= int(os.path.basename(p)[:2]) <= last]
    args = []
    for p in found:
        args += ['-i', p]
    chain = ''.join('[%d:v]scale=%d:-1,format=rgb24,setsar=1[v%d];' % (i, wide, i) for i in range(len(found)))
    chain += ''.join('[v%d]' % i for i in range(len(found))) + 'concat=n=%d:v=1,tile=%dx%d:padding=4:color=gray' % (len(found), across, -(-len(found) // across))
    os.makedirs(HERE + '/show', exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error'] + args + ['-filter_complex', chain, '-frames:v', '1', '-q:v', '3', HERE + '/show/sheet.jpg'], check=True, timeout=60)
    print(' '.join(os.path.basename(p)[:2] for p in found))


if __name__ == '__main__':
    main(*sys.argv[1:])
