"""Joins the three films of the Ancestor Spirit and lays the sound under them. Needs ffmpeg.

    python -E -P cut_ancestor.py [Draft]    from Saved/Movie/Ancestor*[Draft]/f.*.jpeg to Saved/Movie/Ancestor_cg[_Draft].mp4

Also writes a copy that is small enough to send to a phone (Ancestor_cg_phone.mp4) when the frames are the big ones.
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402

MOVIE = os.path.join(HERE, '..', 'Saved', 'Movie')
WHITE, GOLD = '0xD8FBFF', '0x0E1208'  # what the flare burns out to, and what the inside of the golden mist sinks to
# (seconds, colour) at both ends of a film
JOINTS = dict(AncestorRoad=((1.2, 'black'), (.75, WHITE)), AncestorGate=((.9, WHITE), (.55, GOLD)), Ancestor=((.8, GOLD), None))


def main(kind=''):
    args, chain = [], []
    for n, film in enumerate(cue.FILMS):
        long = max(hi for _, hi in cue.frames(film).values())
        have = len(glob.glob(os.path.join(MOVIE, film + kind, 'f.*.jpeg')))
        if have != long:
            raise SystemExit('%s has %d frames, not %d' % (film + kind, have, long))
        args += ['-framerate', str(cue.FPS), '-i', os.path.join(MOVIE, film + kind, 'f.%04d.jpeg')]
        into, away = JOINTS[film]
        looks = ['scale=1920:1080:flags=lanczos'] if not kind else []  # the frames are larger: that is what makes edges clean
        looks += ['fade=t=in:st=0:d=%s:color=%s' % into] if into else []
        looks += ['fade=t=out:st=%.3f:d=%s:color=%s' % ((long / cue.FPS - away[0] - .04,) + away)] if away else []
        chain.append('[%d:v]%s[v%d]' % (n, ','.join(looks + ['setsar=1', 'format=yuv420p']), n))
    chain.append('[v0][v1][v2]concat=n=3:v=1:a=0,tpad=stop_duration=%s:color=black[v]' % cue.TAIL)
    args += ['-i', os.path.join(MOVIE, 'Ancestor_sound.wav')]
    sound = ['-map', '[v]', '-map', '3:a', '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', '-shortest']
    jobs = [('Ancestor_cg%s.mp4' % ('_' + kind if kind else ''), ['-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p'])]
    if not kind:
        jobs.append(('Ancestor_cg_phone.mp4', ['-c:v', 'libx264', '-preset', 'veryslow', '-crf', '18', '-maxrate', '3550k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p']))
    running = [subprocess.Popen(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error'] + args + ['-filter_complex', ';'.join(chain)] + codec + sound + [os.path.join(MOVIE, name)]) for name, codec in jobs]
    for (name, _), p in zip(jobs, running):
        if p.wait():
            raise SystemExit('ffmpeg failed on ' + name)
        print('%s %.1f MB' % (name, os.path.getsize(os.path.join(MOVIE, name)) / 2 ** 20))


if __name__ == '__main__':
    main(*sys.argv[1:])
