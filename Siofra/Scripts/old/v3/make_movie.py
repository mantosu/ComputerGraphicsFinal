"""Turn rendered frames and the sound into a video: python make_movie.py Draft|Final [first-last second]

Writes Saved/Movie/Aldreth_<kind>.mp4 with the draft lines and the title burnt in, for Final also a clean one without any text and a small one for phones.
Needs ffmpeg on the PATH. The words and their times live in aldreth_cue.py, the sound comes from sound.py mix.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aldreth_cue as cue  # noqa: E402

MOVIE = os.path.join(os.path.dirname(HERE), 'Saved', 'Movie')
BLANK = '0xBCC8E6'  # the pale blue the picture dissolves into


def stamp(t):
    return '%d:%02d:%05.2f' % (t // 3600, t // 60 % 60, t % 60)


def subtitles(path):
    rows = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1920', 'PlayResY: 1080', '', '[V4+ Styles]',
            'Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Italic,Spacing,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV',
            'Style: Line,Garamond,56,&H00F6F1EA,&H30100804,&H60000000,-1,0,.5,1,2.8,1.5,2,200,200,60',
            'Style: Name,Garamond,96,&H00F2ECE2,&H96100804,&H00000000,0,0,14,1,1.2,0,5,60,60,0',
            'Style: Deed,Garamond,42,&H00F0E8DE,&H50100804,&H00000000,-1,0,7,1,1.8,0,5,60,60,0', '',
            '[Events]', 'Format: Layer,Start,End,Style,Text']
    for a, z, words in cue.LINES:
        rows.append('Dialogue: 0,%s,%s,Line,{\\fad(250,350)}%s' % (stamp(a), stamp(z), words))
    a, z = (stamp(t) for t in cue.TITLE)
    rows.append('Dialogue: 0,%s,%s,Name,{\\pos(960,936)\\fad(1400,900)}ALDRETH' % (a, z))
    rows.append('Dialogue: 0,%s,%s,Deed,{\\pos(960,1012)\\fad(1900,900)}WARDEN OF THE UNBURIED' % (a, z))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(rows) + '\n')


def main(kind, span=None):
    ext = 'png' if kind == 'Final' else 'jpeg'
    lo, hi = (float(v) for v in span.split('-')) if span else (0., cue.END)
    first, count = int(lo * cue.FPS), int((hi - lo) * cue.FPS)
    gone = [f for f in range(first, first + count) if not os.path.exists(os.path.join(MOVIE, kind, 'f.%04d.%s' % (f, ext)))]
    if gone:
        raise SystemExit('missing %d frames, the first is %d' % (len(gone), gone[0]))
    subtitles(os.path.join(MOVIE, 'lines.ass'))
    a, z, c, e = cue.WHITE  # the fog does most of it, this takes what is left
    white = ["fade=t=out:st=%.2f:d=%.2f:c=%s:enable='between(t,%.2f,%.3f)'" % (a, z - a, BLANK, a, c - .001), "fade=t=in:st=%.2f:d=%.2f:c=%s:enable='between(t,%.2f,%.2f)'" % (c, e - c, BLANK, c, e)]
    ends = ['fade=t=in:st=0:d=1.6', 'fade=t=out:st=%.2f:d=1.3' % (cue.END - 1.4)]
    sound = os.path.join(MOVIE, 'Aldreth_sound.wav')
    heard = ['-ss', str(lo), '-t', str(hi - lo), '-i', sound] if os.path.exists(sound) else []
    track = ['-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '224k'] if heard else []
    versions = [('', ['ass=lines.ass'])] + ([('_clean', [])] if kind == 'Final' and not span else [])
    for tag, words in versions:
        name = 'Aldreth_%s%s.mp4' % (kind, tag)
        chain = ['setpts=PTS+%f/TB' % lo] + white + ends[:1] + words + ends[1:] + ['setpts=PTS-%f/TB' % lo, 'format=yuv420p']  # filters see the film's own time
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-framerate', str(cue.FPS), '-start_number', str(first), '-i', '%s/f.%%04d.%s' % (kind, ext)] + heard +
                       ['-frames:v', str(count), '-vf', ','.join(chain), '-c:v', 'libx264', '-crf', '17' if kind == 'Final' else '20', '-preset', 'medium'] + track +
                       ['-movflags', '+faststart', name], cwd=MOVIE, check=True)
        print(name, '%.1f MB' % (os.path.getsize(os.path.join(MOVIE, name)) / 1e6))
    if kind == 'Final' and not span:
        rate = int(26 * 8000 / cue.END) - 128  # kbit/s that keep it under 30 MB
        for step in ('1', '2'):
            subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', 'Aldreth_Final.mp4', '-vf', 'scale=1280:720:flags=lanczos', '-c:v', 'libx264', '-b:v', '%dk' % rate, '-preset', 'slow',
                            '-pass', step, '-passlogfile', 'small', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', 'Aldreth_small.mp4'], cwd=MOVIE, check=True)
        print('Aldreth_small.mp4', '%.1f MB' % (os.path.getsize(os.path.join(MOVIE, 'Aldreth_small.mp4')) / 1e6))


if __name__ == '__main__':
    main(*sys.argv[1:])
