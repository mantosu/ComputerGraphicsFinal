"""Write the pictures packed in a GLB next to it as separate files. python -I glb_images.py model.glb folder"""
import json
import os
import struct
import sys

data = open(sys.argv[1], 'rb').read()
n = struct.unpack_from('<I', data, 12)[0]
js = json.loads(data[20:20 + n])
blob = data[28 + n:]
print(json.dumps(js['materials'], indent=1))
use = {}
for m in js['materials']:
    p = m.get('pbrMetallicRoughness', {})
    for tag, t in (('color', p.get('baseColorTexture')), ('orm', p.get('metallicRoughnessTexture')), ('normal', m.get('normalTexture')), ('glow', m.get('emissiveTexture'))):
        if t:
            use[js['textures'][t['index']]['source']] = tag
os.makedirs(sys.argv[2], exist_ok=True)
for i, im in enumerate(js.get('images', ())):
    v = js['bufferViews'][im['bufferView']]
    raw = blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    out = os.path.join(sys.argv[2], '%s.%s' % (use.get(i, 'image%d' % i), 'png' if im['mimeType'] == 'image/png' else 'jpg'))
    open(out, 'wb').write(raw)
    print(out, len(raw), struct.unpack_from('>II', raw, 16) if out.endswith('png') else '')
