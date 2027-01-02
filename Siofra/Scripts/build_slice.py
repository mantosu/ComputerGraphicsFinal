"""Build L_SiofraSlice: 100 m of river bank close to final quality, ending at a cleft in the mountain. Run inside Unreal Editor 5.6.

Uses the same world coordinates as the blockout, so the result can be merged back.
Needs import_polyhaven.py (scans) and make_slice_meshes.py (terrain, columns, blocks) to have run.
"""
import glob
import hashlib
import math
import os
import random
import sys

import unreal as ue

HERE = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts'
sys.path.insert(0, HERE)
import build_blockout as b  # noqa: E402
import build_fire as burns  # noqa: E402
import cleft_mesh as cm  # noqa: E402
import slice_mesh as g  # noqa: E402

b.TAG = 'siofra_slice'
b.MAP = '/Game/Maps/L_SiofraSlice'
b.MATS = '/Game/Slice/Materials'
MESHES = '/Game/Slice/Meshes'
PH = '/Game/PolyHaven'

assets, mel, tools, actors = b.assets, b.mel, b.tools, b.actors
node, custom, out, finish = b.node, b.custom, b.out, b.finish
rng = random.Random(2412)
R = rng.uniform
MP = ue.MaterialSamplerType


# ---------------------------------------------------------------- assets
def import_generated():
    """Bring in SourceAssets/generated/*.glb, but only the files whose content changed."""
    found, changed, tasks = {}, {}, []
    for path in sorted(glob.glob(os.path.dirname(HERE) + '/SourceAssets/generated/*.glb')):
        name = os.path.splitext(os.path.basename(path))[0]
        folder = MESHES + '/' + name
        with open(path, 'rb') as f:
            digest = hashlib.md5(f.read()).hexdigest()
        found[name] = first_mesh(folder)
        if not found[name] or assets.get_metadata_tag(found[name], 'source_md5') != digest:
            t = ue.AssetImportTask()
            for k, v in dict(filename=path, destination_path=folder, automated=True, replace_existing=True, save=False,
                             async_=False).items():
                t.set_editor_property(k, v)
            tasks.append(t)
            changed[name] = digest
    if tasks:
        tools.import_asset_tasks(tasks)
    for name, digest in changed.items():
        mesh = found[name] = first_mesh(MESHES + '/' + name)
        n = mesh.get_editor_property('nanite_settings')
        # Translucent parts cannot use Nanite, and thin ones must reach ray-traced reflections unsimplified
        nanite = not name.startswith(('SM_BossWalker', 'SM_BossWeaver', 'SM_DragonGas', 'SM_LakeSheet', 'SM_Bolt'))  # nor can water
        thin = name.startswith(('SM_Leaf', 'SM_Creeper'))  # from afar fewer leaves have to be larger ones, or a tree goes bald
        if n.get_editor_property('enabled') != nanite or thin:
            n.set_editor_property('enabled', nanite)
            if thin:
                try:
                    n.set_editor_property('shape_preservation', ue.NaniteShapePreservation.PRESERVE_AREA)
                except Exception:  # noqa: BLE001 - its name before 5.6
                    n.set_editor_property('preserve_area', True)
            mesh.set_editor_property('nanite_settings', n)  # builds it anew; StaticMeshEditorSubsystem is not there without a window
        assets.set_metadata_tag(mesh, 'source_md5', digest)
        assets.save_loaded_asset(mesh, False)
        ue.log('SIOFRA imported ' + name)
    for folder in assets.list_assets(MESHES, False, True):  # drop meshes whose source file is gone
        folder = folder.rstrip('/')
        if assets.does_directory_exist(folder) and folder.rsplit('/', 1)[1] not in found:
            assets.delete_directory(folder)
            ue.log('SIOFRA removed ' + folder)
    return found


def load_all(folder, kind):
    if not assets.does_directory_exist(folder):
        return []
    got = [ue.load_asset(p.split('.')[0]) for p in sorted(assets.list_assets(folder, True))]
    return [a for a in got if isinstance(a, kind)]


def first_mesh(folder):
    got = load_all(folder, ue.StaticMesh)
    return got[0] if got else None


def scan_textures(name):
    """Diffuse, normal and roughness (in G) of an imported scan."""
    res = {}
    for t in load_all('%s/Models/%s' % (PH, name), ue.Texture2D):
        n = t.get_name().lower()
        res['d' if 'diff' in n else 'n' if 'nor' in n else 'r'] = t
    return res


def tex(name):
    return ue.load_asset('%s/Textures/%s' % (PH, name))


# ---------------------------------------------------------------- materials
def sample(mat, texture, uv, kind='COLOR', param=None, y=0):
    n = mel.create_material_expression(
        mat, ue.MaterialExpressionTextureSampleParameter2D if param else ue.MaterialExpressionTextureSample, -900, y)
    if param:
        n.set_editor_property('parameter_name', param)
    n.set_editor_property('texture', texture)
    n.set_editor_property('sampler_type', getattr(MP, 'SAMPLERTYPE_' + kind))
    n.set_editor_property('sampler_source', ue.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    if uv:
        mel.connect_material_expressions(uv, '', n, 'UVs')
    return n


def scaled_uv(mat, scale):
    n = node(mat, 'TextureCoordinate')
    n.set_editor_property('u_tiling', scale)
    n.set_editor_property('v_tiling', scale)
    return n


def world_uv(mat, metres):
    """World-space mapping, sheared by height so vertical faces do not smear into stripes."""
    return custom2(mat, 'return (P.xy+P.z*float2(.7,.53))/%f;' % (metres * 100.), {'P': node(mat, 'WorldPosition')})


def custom2(mat, code, inputs):
    n = custom(mat, code, inputs)
    n.set_editor_property('output_type', ue.CustomMaterialOutputType.CMOT_FLOAT2)
    return n


def kind_of(texture):
    """Imported linear textures keep whatever compression the importer picked."""
    c = texture.get_editor_property('compression_settings')
    if c == ue.TextureCompressionSettings.TC_NORMALMAP:
        return 'NORMAL'
    if texture.get_editor_property('srgb'):
        return 'COLOR'
    return 'MASKS' if c == ue.TextureCompressionSettings.TC_MASKS else 'LINEAR_COLOR'


def surface_master(name, rough_like):
    """Stone and scans: neutralise colour, grow moss on top faces, darken and polish what the river wets."""
    m = b.new_material(name, two_sided=True)  # the cliff scans are open shells
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    s = {k: node(m, 'ScalarParameter', 0, parameter_name=k, default_value=v)
         for k, v in dict(Tiling=1., Desat=.6, Moss=.5, Bright=1., Detail=0., DetailTiling=9.).items()}
    tint = node(m, 'VectorParameter', 0, parameter_name='Tint', default_value=ue.LinearColor(.82, .92, 1, 1))
    uv = custom2(m, 'return U*S;', {'U': node(m, 'TextureCoordinate'), 'S': s['Tiling']})
    d = sample(m, tex('marble_rock_01_Diffuse'), uv, 'COLOR', 'Diffuse')
    n = sample(m, tex('marble_rock_01_nor_dx'), uv, 'NORMAL', 'Normal')
    r = sample(m, rough_like, uv, kind_of(rough_like), 'Rough')
    # Close-up rock grain for scans that are blown up far beyond their real size
    uv2 = custom2(m, 'return U*S;', {'U': node(m, 'TextureCoordinate'), 'S': s['DetailTiling']})
    d2 = sample(m, tex('marble_rock_01_Diffuse'), uv2)
    n2 = sample(m, tex('mossy_rock_nor_dx'), uv2, 'NORMAL')
    fine = sample(m, tex('mossy_rock_Displacement'), world_uv(m, 1.3), 'MASKS')
    macro = sample(m, tex('brown_mud_Displacement'), world_uv(m, 9.), 'MASKS')
    pos, nrm = node(m, 'WorldPosition'), node(m, 'PixelNormalWS')
    masks = """
float f=F.r, g=G.r;
float moss=saturate((N.z*.75+(f-.45)*2.6+(g-.45)*2.2-1.15+Moss)*2.2)*step(.001,Moss);
float wet=saturate(1.-(P.z-15.-(g-.3)*110.)/45.);
"""
    pins = {'F': fine, 'G': macro, 'P': pos, 'N': nrm, 'Moss': s['Moss']}
    out(custom(m, masks + """
float3 c=lerp(D.rgb,dot(D.rgb,float3(.3,.59,.11)).xxx,Desat)*Tint.rgb*Bright;
c*=lerp(.72,1.18,g)*lerp(1.,dot(D2.rgb,float3(.3,.59,.11))*2.6,Detail);
c=lerp(c,float3(.036,.04,.021)*(.2+1.8*f),moss*.72);
return c*lerp(1.,.52,wet);""", dict(pins, D=d, D2=d2, Detail=s['Detail'], Desat=s['Desat'], Tint=tint,
                                    Bright=s['Bright'])), 'MP_BASE_COLOR')
    out(custom(m, masks + 'return lerp(lerp(clamp(Ro.g,.5,1.),.95,moss),.3,wet*(1.-.6*moss));',
               dict(pins, Ro=r), scalar=True), 'MP_ROUGHNESS')
    out(custom(m, 'return normalize(float3(A.xy+B.xy*Detail*1.2,A.z));', {'A': n, 'B': n2, 'Detail': s['Detail']}),
        'MP_NORMAL')
    return finish(m)


def instance(name, parent, textures=None, scalars=None, tint=None):
    path = b.MATS + '/' + name
    i = ue.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
        name, b.MATS, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, parent)
    for k, v in (textures or {}).items():
        mel.set_material_instance_texture_parameter_value(i, k, v)
    for k, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(i, k, v)
    if tint:
        mel.set_material_instance_vector_parameter_value(i, 'Tint', ue.LinearColor(*tint, 1))
    assets.save_loaded_asset(i, False)
    return i


# The two kilometres before the bank lie higher than any water, so there it is not the height that says where pebbles lie and where mud: patches of a few metres do. Between them
# are flat places in which rain has stayed, and the hue goes slowly from one to the other
REALM_GROUND = """
float z=P.z, a=M1.r, c=M2.r;
float field=.5+.5*sin(P.x*.0041+1.7*sin(P.y*.0026)+2.6*a)*sin(P.y*.0047+1.3*sin(P.x*.0031)+2.6*c);
float slow=.5+.5*sin(P.x*.00083+1.9*sin(P.y*.00061))*sin(P.y*.00097+1.4*sin(P.x*.00071));
float3 w=float3(max(smoothstep(62.,12.,z+(c-.5)*60.),smoothstep(.56,.74,field+(c-.45)*.7)), .55, max(smoothstep(.44,.6,a)*smoothstep(0.,45.,z)*.6,.95*smoothstep(.44,.24,field+(a-.45)*.6)));
float3 h=float3(HA.r,HB.r,HC.r);
float3 k=w+h*.55; float top=max(k.x,max(k.y,k.z))-.16;
k=max(k-top,0.)*step(.01,w); k/=dot(k,1.);
// Along the water: silt where it laps, then a dark wet band whose edge wanders, then stones that are dry and pale
float lap=z+(c-.45)*9.+(a-.42)*7.;
float silt=smoothstep(7.,1.,lap)*smoothstep(-60.,-6.,z)*.62; k=lerp(k,float3(.12,.10,.78),silt);
float height=dot(k,h);
float wet=max(max(smoothstep(15.,5.,lap),.38*smoothstep(46.,14.,z+(a-.35)*50.)),.55*k.z*smoothstep(.62,.30,field));
float pool=.88*smoothstep(.0,.14,(c-.52)*1.1+(a-.42)*.9-height*.34-.06+.10*(slow-.75)-.10*smoothstep(90.,160.,z))*smoothstep(.955,.992,N.z)*smoothstep(4.,16.,z);
"""


def ground_material(title='M_Ground', realm=False):
    m = b.new_material(title)
    m.set_editor_property('used_with_nanite', True)
    layers = [(k, name, 1 / g.TILE[k]) for k, name in
              (('A', 'ganges_river_pebbles'), ('B', 'river_small_rocks'), ('C', 'brown_mud'))]
    pins, look = {}, {}
    for key, name, scale in layers:
        uv = scaled_uv(m, scale)
        look[key] = {'D': sample(m, tex(name + '_Diffuse'), uv), 'N': sample(m, tex(name + '_nor_dx'), uv, 'NORMAL'),
                     'R': sample(m, tex(name + '_Rough'), uv, 'MASKS')}
        pins['H' + key] = sample(m, tex(name + '_Displacement'), uv, 'MASKS')
    pins['M1'] = sample(m, tex('brown_mud_Displacement'), scaled_uv(m, 1 / g.TILE['M1']), 'MASKS')
    pins['M2'] = sample(m, tex('mossy_rock_Displacement'), scaled_uv(m, 1 / g.TILE['M2']), 'MASKS')
    pins['P'] = node(m, 'WorldPosition')
    pins['N'] = node(m, 'VertexNormalWS')
    code = """
float z=P.z, a=M1.r, c=M2.r;
float3 w=float3(smoothstep(62.,12.,z+(c-.5)*60.), .55, smoothstep(.44,.6,a)*smoothstep(0.,45.,z));
float3 h=float3(HA.r,HB.r,HC.r);
float3 k=w+h*.55; float top=max(k.x,max(k.y,k.z))-.16;
k=max(k-top,0.)*step(.01,w); k/=dot(k,1.);
float height=dot(k,h);
float wet=saturate(1.-(z-8.-(a-.35)*90.)/42.);
float pool=smoothstep(.0,.10,(c-.52)*1.1+(a-.42)*.9-height*.34)*smoothstep(.93,.985,N.z)*smoothstep(4.,16.,z)*smoothstep(130.,80.,z);
"""
    if realm:
        code = REALM_GROUND
    out(custom(m, code + """
float3 col=DA.rgb*k.x+DB.rgb*k.y+DC.rgb*k.z;
col=lerp(col,dot(col,float3(.3,.59,.11)).xxx,.62)*float3(.80,.92,1.02);
float moss=smoothstep(%s,c*.6+a*.5+(.5-height)*.35)*smoothstep(35.,85.,z)*(1.-pool);
col=lerp(col,float3(.038,.042,.022)*(.3+1.5*height),moss*.65);
%s
return col*lerp(.8,.36,max(wet,pool));""" % (('.60,.82', 'col*=lerp(float3(.86,.96,1.10),float3(1.16,1.02,.86),slow)*lerp(.78,1.30,smoothstep(.25,.75,field));') if realm else ('.5,.72', '')), dict(pins, **{'D' + x: look[x]['D'] for x in 'ABC'})), 'MP_BASE_COLOR')
    out(custom(m, code + """
float r=RA.r*k.x+RB.r*k.y+RC.r*k.z;
return lerp(lerp(clamp(r,.5,1.),.2,wet*.85),.04,pool);""",
               dict(pins, **{'R' + x: look[x]['R'] for x in 'ABC'}), scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + """
float3 n=NA.xyz*k.x+NB.xyz*k.y+NC.xyz*k.z;
return normalize(lerp(n*float3(1.25,1.25,1.),float3(0,0,1),pool*.97));""",
               dict(pins, NA=look['A']['N'], NB=look['B']['N'], NC=look['C']['N'], N=pins['N'])), 'MP_NORMAL')
    m.set_editor_property('enable_tessellation', False)  # Python in 5.6 cannot reach the displacement pin
    return finish(m)


ROAD_SKY = """
struct F {
  float h(float3 p){ p=frac(p*.3183+.1); p*=17.; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ return .5*n(p)+.27*n(p*2.1+3.)+.15*n(p*4.3+7.)+.08*n(p*8.7+1.); }
} f;
float3 d=-normalize(V);
float up=saturate(d.z);
float w=f.fbm(d*5.);
float cloud=smoothstep(.40,.80,f.fbm(d*3.1+w*.9+.55*(f.fbm(d*11.+2.)-.5)));
cloud*=smoothstep(.04,.17,length(d-float3(.837,.385,.387)));  // a round cloud stood there and looked like a mistake
float veil_=smoothstep(.35,.75,f.fbm(float3(d.xy*5.,d.z*2.4)+w*.7+4.));
float3 col=lerp(float3(.052,.046,.158),float3(.011,.011,.042),smoothstep(-.02,.52,up));
col+=cloud*lerp(float3(.040,.026,.125),float3(.020,.055,.135),smoothstep(.35,.65,f.fbm(d*4.+3.)))*lerp(.30,.85,up);
col*=lerp(.72,1.25,veil_);
for(int i=0;i<4;i++){
  float s_=52.+i*56.;
  float3 p=d*s_,c=floor(p);
  float3 o=float3(f.h(c+.13),f.h(c+17.3),f.h(c+31.7))*.6+.2;
  float keep=step(.700,f.h(c+53.1)), big=pow(f.h(c+97.3),4.);
  float r=length(frac(p)-o)*max(lerp(980.,420.,big)/s_,8.);  // many, and some as large as in the game, but none larger than its cell
  col+=keep*exp(-r*r*1.6)*lerp(float3(.62,.74,1.),float3(1.,.90,.86),f.h(c+71.9))*(.14+2.9*big);
}
return col;"""


REALM_SKY = """
struct F {
  float h(float3 p){ return frac(sin(dot(p,float3(127.1,311.7,74.7)))*43758.5453); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ float s=0,a=.5; for(int k=0;k<5;k++){ s+=a*n(p); p=p*2.03+7.1; a*=.5; } return s; }
} f;
float3 d=-normalize(V);
// The wake: three currents of light come up from the horizon all round and wind into one great whorl overhead, so that whichever way the river
// turns there is one before whoever walks it, and one in the water
float e=saturate(d.z), t=2.5*e+.4*(f.fbm(d*2.3+9.)-.5), cs=cos(t), sn=sin(t);
float2 q=float2(d.x*cs-d.y*sn,d.x*sn+d.y*cs);
float w=f.fbm(d*4.7+2.), a=atan2(q.y,q.x);
float near=.5+.5*cos(3.*a+2.4*(f.fbm(float3(q*2.2,e*1.5)+4.)-.5)-1.1);
float band=pow(near,2.2), core=pow(near,11.);
float3 along=float3(normalize(q+1e-4)*5.5,e*1.6);                                      // long threads that run with the current
float thread=pow(1.-abs(2.*f.fbm(along*1.7+w*.8)-1.),5.), fine=pow(1.-abs(2.*f.fbm(along*4.3+w*1.7+3.)-1.),7.);
// Down to what a pixel can show: without it the clouds look like a small picture that was blown up
float3 bent=d+.035*(float3(f.n(d*17.),f.n(d*17.+40.),f.n(d*17.+80.))-.5);
float grain=f.fbm(bent*27.), wisp=pow(1.-abs(2.*f.fbm(bent*21.+w*2.)-1.),3.);
float cloud=smoothstep(.34,.78,f.fbm(d*3.1+w*.9)+.42*(grain-.48));
float lanes=smoothstep(.50,.62,f.fbm(along*2.6+w*2.+11.)+.34*(grain-.48))*smoothstep(.1,.7,band);
float eye=exp(-dot(q,q)*7.)*step(0.,d.z);
float3 col=lerp(float3(.0050,.0125,.0330),float3(.0022,.0034,.0140),smoothstep(-.05,.55,d.z));
float3 tint=lerp(float3(.085,.042,.270),float3(.010,.125,.205),smoothstep(.40,.72,f.fbm(d*3.0+3.)+.12*sin(3.*a)));
float rich=lerp(.45,1.75,smoothstep(.30,.70,grain))+.9*wisp*band;
col+=cloud*tint*(.12+.55*band)*rich;
col+=tint*(.85*thread*band+1.5*fine*core)*lerp(.6,1.5,smoothstep(.3,.7,grain))+core*float3(.060,.062,.150)*(.25+.8*w*w)*rich;
col+=eye*float3(.060,.110,.200)*(.6+1.2*thread)*rich;
col*=1.-.74*lanes;
for(int k=0;k<6;k++){                                                                  // from the scattered ones to the dust of them that lies in the currents
  float s=k<5?60.+k*58.:430.;
  float3 p=d*s,c=floor(p);
  float3 o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float keep=step(k<5?.950-.06*band-.15*core:1.02-.13*band-.30*core*cloud,f.h(c+53.))*(1.-.8*lanes), m=f.h(c+97.);
  float r=length(frac(p)-o)/s*(k<5?1750.-800.*pow(m,8.):1600.);                        // the bright ones are larger, or all look like the same grain of salt
  col+=keep*exp(-r*r*1.6)*lerp(float3(.4,.7,1.),float3(1.,.86,.74),f.h(c+71.))*(k<5?.10+.5*m*m*m+6.*pow(m,24.):.08+.30*m*m);
}
for(int j=0;j<2;j++){                                                                  // and few that are large, each with a breath of light round it
  float s=11.+j*8.;
  float3 p=d*s+j*31.7,c=floor(p), o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.4+.3;
  float r=length(frac(p)-o)/s, m=f.h(c+97.), keep=step(.93,f.h(c+53.))*smoothstep(.30,.10,r*s);
  col+=keep*lerp(float3(.45,.72,1.),float3(1.,.84,.70),f.h(c+71.))*(.35+m*m)*(9.*exp(-r*r*9e5)+.07*exp(-r*520.)+.010*exp(-r*90.));
}
return lerp(float3(.006,.017,.042),col,smoothstep(-.10,.06,d.z));"""


def star_material():
    """Over the two kilometres before the bank a deep blue with a river of stars in it (REALM_SKY); over the river teal and violet; once one has come through the cleft it has
    turned into the lighter violet over the road (ROAD_SKY)."""
    m = b.new_material('M_SliceStars', unlit=True, two_sided=True)
    view = node(m, 'CameraVectorWS')
    river = """
struct F {
  float h(float3 p){ return frac(sin(dot(p,float3(127.1,311.7,74.7)))*43758.5453); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ float s=0,a=.5; for(int k=0;k<6;k++){ s+=a*n(p); p=p*2.03+7.1; a*=.5; } return s; }
} f;
float3 d=-normalize(V);
float cloud=smoothstep(.40,.82,f.fbm(d*3.1+f.fbm(d*5.)*.9));
float band=exp(-6.*abs(d.y*.8+.18*sin(d.x*4.)-.06));
float3 col=float3(.007,.013,.036);
col+=cloud*(.2+band)*lerp(float3(.13,.09,.42),float3(.04,.36,.5),smoothstep(.35,.65,f.fbm(d*4.+3.)))*1.35;
for(int k=0;k<4;k++){
  float s=60.+k*62.;
  float3 p=d*s,c=floor(p);
  float3 o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float keep=step(.955-.09*band,f.h(c+53.));
  float r=length(frac(p)-o)/s*1100.;
  col+=keep*exp(-r*r*1.6)*lerp(float3(.4,.7,1.),float3(1.,.88,.75),f.h(c+71.))*(.12+4.5*pow(f.h(c+97.),12.));
}
return lerp(float3(.022,.030,.085),col,smoothstep(-.10,.20,d.z));  // never quite black at the edge of the world
"""
    # Only the one that is seen is worked out: all three for every pixel would cost thrice as much
    out(custom(m, 'struct R_ { float3 go(float3 V){ %s } } realm_;\nstruct A_ { float3 go(float3 V){ %s } } river_;\nstruct B_ { float3 go(float3 V){ %s } } road_;' % (REALM_SKY, river, ROAD_SKY) + """
float a=smoothstep(600.,6000.,C.x), b=smoothstep(17300.,19300.,C.x); float3 res=0;
[branch] if(a<1.) res+=(1.-a)*realm_.go(V);
[branch] if(a>0.&&b<1.) res+=a*(1.-b)*river_.go(V);
[branch] if(b>0.) res+=b*road_.go(V);
return res;""", {'V': view, 'C': node(m, 'CameraPositionWS')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def mote_material():
    """Every one of them drifts on a slow way of its own and glows now stronger, now weaker."""
    m = b.new_material('M_Mote', unlit=True)
    own, clock = node(m, 'PerInstanceRandom'), node(m, 'Time')
    soft_spark(m, 'float a=I*6.283; return float3(.7,3.6,5.2)*f*.85*(.30+.95*pow(.5+.5*sin(T*(.5+.6*frac(I*7.3))+a*5.),2.));', {'I': own, 'T': clock})
    out(custom(m, """
float a=I*6.283, s=.65+.7*frac(I*13.7);
float3 slow=float3(sin(T*.31*s+a),cos(T*.26*s+a*1.7),sin(T*.22*s+a*2.3))*float3(62.,62.,40.);
float3 quick=float3(sin(T*.90*s+a*3.1),cos(T*.77*s+a*4.3),sin(T*1.05*s+a*5.9))*float3(11.,11.,8.);
return slow+quick+N*1.2;  // the glow round it needs room""", {'I': own, 'T': clock, 'N': node(m, 'VertexNormalWS')}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def water_material(name='M_RiverWater', haze=(.011, .026, .044), ripple=1.):
    m = b.new_material(name)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
    w = mel.create_material_expression(m, ue.MaterialExpressionSingleLayerWaterMaterialOutput, -300, 600)
    for pin, col in (('ScatteringCoefficients', (.00012, .00036, .0005)), ('AbsorptionCoefficients', (.009, .0052, .0042))):
        c = node(m, 'Constant3Vector', 600, constant=ue.LinearColor(*col, 1))
        if not mel.connect_material_expressions(c, '', w, pin):
            ue.log_warning('SIOFRA water pin missing: ' + pin)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(0, 0, 0, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.015), 'MP_ROUGHNESS')  # near mirror: rougher water leaves grain in the reflections
    out(node(m, 'Constant', r=.5), 'MP_SPECULAR')
    # Lumen reflections leave out the height fog, so give grazing angles the fog colour back
    out(custom(m, 'return float3(%f,%f,%f)*pow(1.-saturate(V.z),4.);' % haze, {'V': node(m, 'CameraVectorWS')}),
        'MP_EMISSIVE_COLOR')
    # Two drifting copies of a soft normal map read as slow current
    pos, clock = node(m, 'WorldPosition'), node(m, 'Time')
    waves = [sample(m, tex('brown_mud_nor_dx'), custom2(m, 'return P.xy/%f+T*float2(%f,%f);' % w, {'P': pos, 'T': clock}),
                    'NORMAL') for w in ((900., .012, .004), (330., -.02, .011))]
    out(custom(m, 'return normalize(float3((A.xy*.055+B.xy*.04)*%f,1.));' % ripple, {'A': waves[0], 'B': waves[1]}), 'MP_NORMAL')
    return finish(m)


FLAME = (180., 270.)  # width and height of the box in which build_cine.py marches a flame of its own, cm


def soft_spark(m, color, pins, sharp=9.):
    """Something small that glows: bright in its middle, nothing at its rim, so that nobody sees the ball it is painted on."""
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    pins = dict(pins, N=node(m, 'VertexNormalWS'), V=node(m, 'CameraVectorWS'))
    out(custom(m, 'float f=saturate(dot(normalize(N),V)); f=pow(f,%f)+.10*f*f*f; %s' % (sharp, color), pins), 'MP_EMISSIVE_COLOR')


def coal_material():
    m = b.new_material('M_Coal')
    m.set_editor_property('used_with_nanite', True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(.012, .01, .009, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.9), 'MP_ROUGHNESS')
    glow = sample(m, tex('mossy_rock_Displacement'), world_uv(m, .55), 'MASKS')
    out(custom(m, 'return float3(9.,1.9,.18)*pow(1.-smoothstep(.2,.75,G.r),2.);', {'G': glow}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def ember_material():
    m = b.new_material('M_Ember', unlit=True)
    own, clock = node(m, 'PerInstanceRandom'), node(m, 'Time')
    # Sparks: each one rises, sways, dies, and begins again below; it cools from yellow to red on its way
    soft_spark(m, 'float u=frac(T*(.22+.2*frac(I*5.7))+I*9.1); return lerp(float3(26.,9.,1.9),float3(20.,2.6,.25),saturate(u*1.5))*f*1.3*smoothstep(0.,.12,u)*pow(1.-u,1.5);', {'I': own, 'T': clock}, 5.)
    out(custom(m, """
float u=frac(T*(.22+.2*frac(I*5.7))+I*9.1), a=I*6.283;
return float3(sin(T*1.9+a*3.)*16.*u+sin(T*5.3+a*7.)*5.*u,cos(T*1.6+a*5.)*16.*u,-70.+230.*u);""", {'I': own, 'T': clock}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def flame_proxy_material():
    m = b.new_material('M_FlameProxy', unlit=True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(3.2, 1.0, .15, 1)), 'MP_EMISSIVE_COLOR')
    return finish(m)


def cleft_material(title='M_CleftRock', sizes=(5.2, 2.3), gain=.78, streaks=0., mossy=.75, veins=1., bumps=1., tint=(.80, .87, .98), more='', shine='', fine=0.,
                   scans=('marble_rock_01', 'mossy_rock', 'marble_rock_01'), grit=(.04, .42), apart=False, rides=False):
    """Bare rock mapped from three sides, coloured like the scanned cliffs it stands next to. more: HLSL that changes the colour col before it gets wet; shine: HLSL that
    returns what glows on it. Both may use U (uv of the mesh) and T (time). fine: metres of a third, small picture, the grain one sees when one stands before it; grit: how dark and how bright that one is.
    apart: every hewn stone (its number is below zero in U.x) is cut from another place of the rock, so that no crack runs on from one into the next.
    rides: for a thing that moves: the picture lies on the thing and not on the world, or it would slide over the stone; and it is never wet from below."""
    m = b.new_material(title, two_sided=True)
    also = {k: node(m, kind) for k, kind, sign in (('U', 'TextureCoordinate', 'U.'), ('T', 'Time', 'T*')) if sign in more + shine}
    cut = {'U': node(m, 'TextureCoordinate')} if apart else {}
    moved = 'float o=U.x<-.0005?floor(-U.x*997.):0.; P+=frac(o*float3(.6180,.7549,.5698))*float3(1310.,1730.,1490.);\n' if apart else ''
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('tangent_space_normal', False)
    p, n = node(m, 'WorldPosition'), node(m, 'VertexNormalWS')
    lies = n                                               # the normal that says from which side the picture comes
    if rides:
        there = node(m, 'TransformPosition', transform_source_type=ue.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=ue.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        lies = node(m, 'Transform', transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        if not mel.connect_material_expressions(p, '', there, '') or not mel.connect_material_expressions(n, '', lies, ''):
            raise RuntimeError('cannot connect what rides in ' + title)
        p = custom(m, 'return P+float3(0.,0.,2000.);', {'P': there})
    look = {}
    for tag, name, metres in (('A', scans[0], sizes[0]), ('B', scans[1], sizes[1])) + ((('C', scans[2], fine),) if fine else ()):
        for axis, uv in (('X', 'P.yz'), ('Y', 'P.xz'), ('Z', 'P.xy')):
            at = custom2(m, moved + 'return %s/%f;' % (uv, metres * 100), dict(cut, P=p))
            look['D' + tag + axis] = sample(m, tex(name + '_Diffuse'), at)
            look['N' + tag + axis] = sample(m, tex(name + '_nor_dx'), at, 'NORMAL')
    big = sample(m, tex('brown_mud_Displacement'), world_uv(m, 17.), 'MASKS')
    code = """
float3 w=pow(abs(M),5.); w/=dot(w,1.);
float3 L=float3(.3,.59,.11);
float a=dot(DAX.rgb*w.x+DAY.rgb*w.y+DAZ.rgb*w.z,L), c=dot(DBX.rgb*w.x+DBY.rgb*w.y+DBZ.rgb*w.z,L);
float wet=saturate(1.-(P.z-20.-(G.r-.4)*150.)/90.);
float moss=smoothstep(.55,.95,N.z+(c-.2)*1.2)*smoothstep(900.,60.,P.z);
"""
    small = 'float grit=dot(DCX.rgb*w.x+DCY.rgb*w.y+DCZ.rgb*w.z,L); col*=lerp(.62,1.42,smoothstep(%f,%f,grit));' % grit if fine else ''
    colors = dict({k: v for k, v in look.items() if k[0] == 'D'}, M=lies, **also)
    # Rain marks: the same noise stretched along the vertical
    rain = sample(m, tex('brown_mud_Displacement'), custom2(m, 'return float2((P.x+P.y)/260.,P.z/2100.);', {'P': p}), 'MASKS')
    out(custom(m, code + """
float3 col=lerp(.17,lerp(a,c,.45),%f)*float3(%f,%f,%f)*lerp(.55,1.05,G.r)*%f;
col*=1.-%f*smoothstep(.42,.62,Q.r)*(1.-abs(N.z));
col=lerp(col,float3(.036,.04,.021)*(.3+2.6*c),moss*%f);
%s
%s
return col*lerp(1.,.45,wet);""" % ((veins,) + tint + (gain, streaks, mossy, more, small)), dict(pins_of(p, n, big), Q=rain, **colors)), 'MP_BASE_COLOR')
    if shine:
        out(custom(m, code + shine, dict(pins_of(p, n, big), Q=rain, **colors)), 'MP_EMISSIVE_COLOR')
    out(custom(m, code + 'return lerp(lerp(.78,.95,moss),.24,wet);', dict(pins_of(p, n, big), **colors), scalar=True), 'MP_ROUGHNESS')
    out(custom(m, """
float3 w=pow(abs(M),5.); w/=dot(w,1.);
float2 x=(NAX.xy+NBX.xy*.8)*w.x, y=(NAY.xy+NBY.xy*.8)*w.y, z=(NAZ.xy+NBZ.xy*.8)*w.z;
%s
return normalize(N+(float3(0,x.x,x.y)+float3(y.x,0,y.y)+float3(z.x,z.y,0))*%f);""" % ('x+=NCX.xy*.75*w.x; y+=NCY.xy*.75*w.y; z+=NCZ.xy*.75*w.z;' if fine else '', bumps),
               dict({'N': n, 'M': lies}, **{k: v for k, v in look.items() if k[0] == 'N'})), 'MP_NORMAL')
    return finish(m)


def pins_of(p, n, big):
    return {'P': p, 'N': n, 'G': big}


def flicker_material():
    """Light function: the fire's light breathes a little."""
    m = b.new_material('M_FireFlicker')
    m.set_editor_property('material_domain', ue.MaterialDomain.MD_LIGHT_FUNCTION)
    out(custom(m, 'return (.86+.08*sin(T*9.1+sin(T*3.7)*2.)+.06*sin(T*23.+sin(T*7.)*3.)).xxx;', {'T': node(m, 'Time')}),
        'MP_EMISSIVE_COLOR')
    return finish(m)


def leaf_material(name, scan, tint):
    m = b.new_material(name, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_MASKED)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    t = scan_textures(scan)
    d = sample(m, t['d'], None, kind_of(t['d']))
    col = custom(m, 'return lerp(D.rgb,dot(D.rgb,float3(.3,.59,.11)).xxx,.55)*float3(%f,%f,%f);' % tint, {'D': d})
    out(col, 'MP_BASE_COLOR')
    out(custom(m, 'return C*.45;', {'C': col}), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.6), 'MP_ROUGHNESS')
    mel.connect_material_property(sample(m, t['n'], None, kind_of(t['n'])), 'RGB', ue.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(sample(m, tex(scan + '_alpha_2k'), None, 'MASKS'), 'R',
                                  ue.MaterialProperty.MP_OPACITY_MASK)
    return finish(m)


def build_materials():
    m = {'Stars': star_material(), 'Mote': mote_material(), 'Water': water_material(), 'Ground': ground_material(),
         'Flame': burns.orange(), 'Coal': coal_material(), 'Ember': ember_material(), 'Flicker': flicker_material(),
         'FlameProxy': flame_proxy_material(), 'CleftRock': cleft_material(gain=1.05),
         'FarRock': cleft_material('M_FarRock', (13., 5.7), gain=1.25, mossy=.35), 'GateStone': cleft_material('M_GateStone', (2.9, 1.3), gain=1.35, streaks=.35, mossy=.5)}
    masters = {}
    looks = dict(coastal_cliff_02=dict(Desat=.7, Moss=.3, Bright=.62),
                 mountainside=dict(Desat=.85, Moss=.12, Bright=.5, Detail=.8),
                 boulder_01=dict(Desat=.85, Moss=.35, Bright=.55), rock_moss_set_01=dict(Desat=.6, Moss=.55, Bright=.6),
                 rock_moss_set_02=dict(Desat=.5, Moss=.45, Bright=.65))
    for name, scalars in looks.items():
        t = scan_textures(name)
        kind = kind_of(t['r'])
        if kind not in masters:  # a texture parameter cannot switch sampler type, so one master per type
            masters[kind] = surface_master('M_Surface_' + kind, t['r'])
        m[name] = instance('MI_' + name, masters[kind], {'Diffuse': t['d'], 'Normal': t['n'], 'Rough': t['r']}, scalars)
    t = scan_textures('rock_moss_set_02')
    m['Pebble'] = instance('MI_Pebble', masters[kind_of(t['r'])], {'Diffuse': t['d'], 'Normal': t['n'], 'Rough': t['r']},
                           dict(Desat=.75, Moss=0., Bright=1.15))
    r = tex('marble_rock_01_Rough')
    if 'MASKS' not in masters:
        masters['MASKS'] = surface_master('M_Surface_MASKS', r)
    m['Stone'] = instance('MI_Stone', masters['MASKS'], {
        'Diffuse': tex('marble_rock_01_Diffuse'), 'Normal': tex('marble_rock_01_nor_dx'), 'Rough': r},
        dict(Tiling=.42, Desat=.55, Moss=.3, Bright=.52))
    m['Brazier'] = instance('MI_Brazier', masters['MASKS'], {
        'Diffuse': tex('marble_rock_01_Diffuse'), 'Normal': tex('marble_rock_01_nor_dx'), 'Rough': r},
        dict(Tiling=.8, Desat=.6, Moss=.12, Bright=.36))
    m['Fern'] = leaf_material('M_Fern', 'fern_02', (.6, .78, .8))
    m['Grass'] = leaf_material('M_Grass', 'grass_bermuda_01', (.55, .68, .72))
    return m


# ---------------------------------------------------------------- placement
def transform(mesh, x, y, z, rot, scale):
    """Transform that puts the bottom centre of the mesh bounds at x, y, z."""
    box = mesh.get_bounding_box()
    v = ue.Vector((box.min.x + box.max.x) / 2 * scale, (box.min.y + box.max.y) / 2 * scale, box.min.z * scale)
    v = ue.MathLibrary.greater_greater_vector_rotator(v, rot)
    return ue.Transform(ue.Vector(x - v.x, y - v.y, z - v.z), rot, ue.Vector(scale, scale, scale))


def rot(roll=0., pitch=0., yaw=0.):
    return ue.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def place(mesh, mat, folder, x, y, z, r=None, scale=1., label=None):
    t = transform(mesh, x, y, z, r or rot(), scale)
    a = actors.spawn_actor_from_class(ue.StaticMeshActor, t.translation, r or rot())
    a.set_actor_scale3d(t.scale3d)
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_material(0, M[mat])
    return b.register(a, label or mesh.get_name(), folder)


def scatter(mesh, mat, folder, transforms, shadow=True):
    """One actor holding many instances. Returns the component."""
    a = b.register(actors.spawn_actor_from_class(ue.Actor, ue.Vector()), mesh.get_name() + '_x%d' % len(transforms), folder)
    sub = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    lib = ue.SubobjectDataBlueprintFunctionLibrary
    root = sub.k2_gather_subobject_data_for_instance(a)[0]
    handle, why = sub.add_new_subobject(ue.AddNewSubobjectParams(
        parent_handle=root, new_class=ue.HierarchicalInstancedStaticMeshComponent, blueprint_context=None))
    if not lib.is_handle_valid(handle):
        raise RuntimeError('cannot add instances: %s' % why)
    c = lib.get_associated_object(lib.get_data(handle))
    c.set_static_mesh(mesh)
    c.set_material(0, M[mat])
    c.set_cast_shadow(shadow)
    c.add_instances(transforms, False, True)
    return c


def shore_y(x, side=1):
    """Actual water line at x, searched outwards from the river centre."""
    y = g.river_y(x)
    while g.ground(x, y) < 0:
        y += side * 10
    return y


COLUMNS = []  # x, y of every column foot, used to pile rubble


def build_ground():
    place_at_origin('SM_GroundFar', 'Ground')
    for name in sorted(G):
        if name.startswith(('SM_Near_', 'SM_Pebbles_')):
            place_at_origin(name, 'Ground')
    a = b.put('Plane', 'Water', 'River', (-5000, 0, 0), (230000, 230000, 100), label='RiverSurface', shadow=False)  # from the reeds of realm_shape.py to behind the road to the remains
    a.static_mesh_component.set_material(0, M['Water'])


def place_at_origin(name, mat):
    a = actors.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector())
    a.static_mesh_component.set_static_mesh(G[name])
    a.static_mesh_component.set_material(0, M[mat])
    return b.register(a, name, 'Ground')


def build_cavern():
    a = b.put('Sphere', 'Stars', 'Cavern', (-5000, 0, 0), (230000, 230000, 230000), label='StarCeiling', shadow=False)  # round everything one can walk to
    c = a.static_mesh_component
    c.set_editor_property('affect_dynamic_indirect_lighting', False)
    c.set_editor_property('affect_distance_field_lighting', False)
    c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)

    cliff, slab = S['coastal_cliff_02'][0], S['mountainside'][0]
    for side in (-1, 1):
        # A broken ledge behind the colonnade, then the cave wall proper
        for i in range(11):
            x = 5200 + i * 2300 + R(-500, 500)
            y = g.river_y(x) + side * R(4700, 5600)
            turn, s = R(-6, 6), R(.9, 1.35)
            place(cliff, 'coastal_cliff_02', 'Cavern', x, y, g.ground(x, y, False) - 260,
                  rot(R(-3, 3), R(-3, 3), (180 if side > 0 else 0) + turn), s, 'Ledge')
            # The scan is an open shell; boulders lean on both ends and along the top to hide its paper-thin rim
            along, across = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            for t in (-1, -.94, -.5, 0, .5, .94, 1):
                rock = rng.choice(S['rock_moss_set_01'])
                end = abs(t) > .9
                back = -side * R(180, 380) * s if end else side * R(120, 300) * s
                bx, by = x + t * 1950 * s * along, y + t * 1950 * s * across + back
                size = R(2.4, 3.6) if end else R(2., 3.)
                bz = g.ground(bx, by, False) + (R(-160, 320) if end else 1000 * s - 260 - 130 * size)
                place(rock, 'rock_moss_set_01', 'Cavern', bx, by, bz, rot(R(-25, 25), R(-25, 25), R(0, 360)), size, 'LedgeRock')
        for i in range(11):
            x = 3500 + i * 2900 + R(-600, 600)
            y = side * R(7600, 9800) - (800 if side > 0 else 3000)
            s = R(4.2, 7.5)
            place(slab, 'mountainside', 'Cavern', x, y, -700, rot(R(-6, 6), R(-9, 9), (180 if side > 0 else 0) + R(-24, 24)),
                  s, 'CaveWall')
    for i in range(16):
        t = math.radians(-75 + 150 * i / 15.)
        if abs(t) < .13:
            continue
        s = R(6, 11)
        place(slab, 'mountainside', 'Cavern', 14000 + 20000 * math.cos(t), 16000 * math.sin(t), -1200,
              rot(0, R(-8, 8), 90 + math.degrees(t) + R(-20, 20)), s, 'FarWall')


def build_columns():
    for side in (-1, 1):
        for i in range(12):
            x = 3600 + i * 1750 + R(-60, 60)
            y = g.river_y(x) + side * 2500 + R(-50, 50)
            z = g.ground(x, y)
            kind = 'SM_ColumnBrokenA' if (side, i) in ((1, 3), (-1, 5), (1, 8)) else \
                'SM_ColumnBrokenB' if (side, i) in ((-1, 3), (1, 6)) else rng.choice(('SM_ColumnA', 'SM_ColumnB'))
            lean = rot(R(-1.6, 1.6), R(-1.6, 1.6), R(0, 360))
            place(G['SM_Plinth'], 'Stone', 'Colonnade', x, y, z - 30, rot(R(-1.5, 1.5), R(-1.5, 1.5), R(-6, 6)))
            place(G[kind], 'Stone', 'Colonnade', x, y, z + 28, lean)
            COLUMNS.append((x, y, side))
    # Lintels that still span two standing columns
    for side, i in ((1, 4), (1, 9), (-1, 1), (-1, 7), (-1, 9)):
        c = [p for p in COLUMNS if p[2] == side]
        (x0, y0, _), (x1, y1, _) = c[i], c[i + 1]
        place(G['SM_Lintel'], 'Stone', 'Colonnade', (x0 + x1) / 2, (y0 + y1) / 2,
              g.ground((x0 + x1) / 2, (y0 + y1) / 2) + 3215, rot(0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))))
    # What fell off the broken ones
    for x, y, yaw, s in ((8900, 760, 62, .8), (10250, 640, -25, .85), (9750, 1380, 96, .7)):
        drum = place(G['SM_Drum'], 'Stone', 'Rubble', x, y, g.ground(x, y) + 80, rot(0, 0, yaw), s, 'FallenDrum')
        drum.set_actor_rotation(rot(90 + R(-7, 7), 0, yaw), False)
    for _ in range(46):
        cx, cy, side = rng.choice([p for p in COLUMNS if 6500 < p[0] < 16000])
        a, d = R(0, 2 * math.pi), R(230, 900)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        name = rng.choice(('SM_BlockA', 'SM_BlockB', 'SM_BlockB', 'SM_BlockC', 'SM_BlockC'))
        place(G[name], 'Stone', 'Rubble', x, y, g.ground(x, y) - R(8, 34), rot(R(-22, 22), R(-22, 22), R(0, 360)), R(.8, 1.3))


def build_rocks():
    big = [(m, 'rock_moss_set_01') for m in S['rock_moss_set_01']] + [(m, 'rock_moss_set_02') for m in S['rock_moss_set_02']]
    big += [(S['boulder_01'][0], 'boulder_01')] * 2
    for lo, hi, count, top in ((5900, 10700, 62, .62), (10700, 22000, 90, 1.5)):
        for _ in range(count):
            x = R(lo, hi)
            side = 1 if hi < 11000 and rng.random() < .75 else rng.choice((-1, 1))
            edge = g.river_y(x) + side * g.river_half(x, side)
            y = edge + side * (rng.gauss(0, 170) if rng.random() < .6 else R(300, 2600))
            if any(math.hypot(x - p[0], y - p[1]) < 330 for p in KEEP_CLEAR):
                continue
            mesh, mat = rng.choice(big)
            s = .12 + top * rng.random() ** 2.6
            place(mesh, mat, 'Rocks', x, y, g.ground(x, y) - 45 * s - 6, rot(R(-14, 14), R(-14, 14), R(0, 360)), s)
    loose_stones(14000, 5950, 10600, lambda x: R(-650, 2250))


def loose_stones(count, x0, x1, pick_y):
    """Small stones, clustered by noise."""
    piles = {m: [] for m in S['rock_moss_set_02']}
    for _ in range(count):
        x = R(x0, x1)
        y = pick_y(x)
        d = g.shore(x, y)
        if d < -260 or rng.random() > .12 + .9 * g.smooth(-.1, .5, g.noise(x / 240., y / 240., 21)):
            continue
        mesh = rng.choice(S['rock_moss_set_02'])
        s = .025 + .15 * rng.random() ** 4
        piles[mesh].append(transform(mesh, x, y, g.ground(x, y) - 22 * s - 1, rot(R(-30, 30), R(-30, 30), R(0, 360)), s))
    for mesh, t in piles.items():
        scatter(mesh, 'Pebble', 'Stones', t)


def build_plants():
    grass(110000, 5950, 10600, lambda x: R(-300, 2250))
    ferns(170, (6500, 12500), 6000, 10600, lambda x: R(300, 2250))


def grass(count, x0, x1, pick_y):
    blades = {m: [] for m in S['grass_bermuda_01'] if not any(k in m.get_name() for k in ('dead', 'seedling', 'single'))}
    keys = list(blades)
    for _ in range(count):
        x = R(x0, x1)
        y = pick_y(x)
        d = g.shore(x, y)
        patch = g.noise(x / 170., y / 170., 33) + .55 * g.noise(x / 60., y / 60., 34)
        if d < 60 or patch < .32 - .12 * g.smooth(300, 1500, d):
            continue
        mesh = rng.choice(keys)
        s = R(1.3, 2.9) * (.7 + .8 * g.smooth(.3, .8, patch))
        blades[mesh].append(transform(mesh, x, y, g.ground(x, y) - 1.5, rot(R(-14, 14), R(-14, 14), R(0, 360)), s))
    for mesh, t in blades.items():
        if t:
            scatter(mesh, 'Grass', 'Plants', t)


def ferns(count, columns, x0, x1, pick_y):
    """Most of them gather round the feet of the columns whose x lies inside `columns`."""
    ferns = {m: [] for m in S['fern_02']}
    for _ in range(count):
        if rng.random() < .6:
            cx, cy, _ = rng.choice([p for p in COLUMNS if columns[0] < p[0] < columns[1] and p[2] > 0])
            a, d = R(0, 2 * math.pi), R(200, 420)
            x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        else:
            x = R(x0, x1)
            y = pick_y(x)
        if g.shore(x, y) < 160 or math.hypot(x - EYE[0], y - EYE[1]) < 220:
            continue
        mesh = rng.choice(S['fern_02'])
        ferns[mesh].append(transform(mesh, x, y, g.ground(x, y) - 3, rot(R(-9, 9), R(-9, 9), R(0, 360)), R(.55, 1.25)))
    for mesh, t in ferns.items():
        if t:
            scatter(mesh, 'Fern', 'Plants', t)


def build_fire():
    fire(*FIRE)


def fire(x, y, z=None):
    z = g.ground(x, y) if z is None else z
    place(G['SM_Plinth'], 'Stone', 'Fire', x, y, z - 42, rot(1.2, -.8, 14), .42, 'FirePlinth')
    place(G['SM_Brazier'], 'Brazier', 'Fire', x, y, z - 14, rot(.8, .6, 14), 1., 'FirePillar')
    flames(x, y, z - 14 + 318)


def flames(x, y, bowl, power=150., reach=3600., shadow=True, sparks_=46):
    """Coals, fire, its light and its sparks on something whose top is at `bowl`."""
    for i in range(11):
        a, d = R(0, 2 * math.pi), R(0, 36)
        place(G['SM_BlockC'], 'Coal', 'Fire', x + d * math.cos(a), y + d * math.sin(a), bowl + 3 + d * .3,
              rot(R(-30, 30), R(-30, 30), R(0, 360)), R(.22, .34), 'Coal')
    burns.stand('Flame', 'Flame', 'Fire', (x, y, bowl - 6), burns.BOX)
    # Lumen reflections skip translucent surfaces, so an unseen glowing body stands in for the flame in the water
    proxy = b.put('Sphere', 'FlameProxy', 'Fire', (x, y, bowl + 85), (62, 62, 150), label='FlameReflection', shadow=False)
    c = proxy.static_mesh_component
    c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    c.set_editor_property('affect_indirect_lighting_while_hidden', True)
    c.set_visibility(False)
    lamp = b.register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(x, y, bowl + 95)), 'FireLight', 'Fire')
    c = lamp.point_light_component
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(power)
    c.set_light_color(ue.LinearColor(1, .43, .13, 1))
    c.set_attenuation_radius(reach)
    c.set_cast_shadows(shadow)
    c.set_source_radius(28)
    c.set_editor_property('volumetric_scattering_intensity', 1.5)
    c.set_light_function_material(M['Flicker'])
    sparks = []
    for _ in range(sparks_):
        h = 380 * rng.random() ** 1.3
        a, d = R(0, 2 * math.pi), R(4, 26) + h * .13
        s = R(.006, .016)
        sparks.append(ue.Transform(ue.Vector(x + d * math.cos(a) + h * .12, y + d * math.sin(a), bowl + 90 + h), rot(),
                                   ue.Vector(s, s, s * 1.8)))
    scatter(b.SHAPES['Sphere'], 'Ember', 'Fire', sparks, shadow=False)


def build_light():
    b.build_light()
    named = {a.get_actor_label(): a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG)}
    # Key light crosses the river, so the columns get a lit side facing the water
    key = named['CeilingGlow']
    key.set_actor_rotation(rot(0, -36, 78), False)
    key.tags = [ue.Name(b.TAG), ue.Name('Key')]  # SiofraJourney.cpp changes its colour behind the blue gate
    c = key.get_component_by_class(ue.DirectionalLightComponent)
    c.set_editor_property('forward_shading_priority', 1)
    c.set_intensity(3.2)
    c.set_light_color(ue.LinearColor(.64, .79, 1, 1))
    c.set_editor_property('volumetric_scattering_intensity', 1.6)
    c.set_editor_property('light_source_angle', 2.5)
    fill((.46, .50, 1.), 1.0, -24, -68)  # what the key leaves in shadow is violet, as in the Eternal City, and not black
    fill((.30, .62, .95), .45, -14, 12)  # and the fronts of the mountains one walks towards
    named['StarAmbient'].light_component.set_intensity(4.6)
    s = named['Grade'].get_editor_property('settings')
    for k, v in dict(color_saturation=ue.Vector4(1.1, 1.1, 1.1, 1), color_contrast=ue.Vector4(1.08, 1.08, 1.08, 1),
                     auto_exposure_bias=1.3, lumen_skylight_leaking=.12).items():
        s.set_editor_property('override_' + k, True)
        s.set_editor_property(k, v)
    named['Grade'].set_editor_property('settings', s)
    c = named['CaveMist'].component
    c.set_fog_density(.034)
    c.set_editor_property('fog_cutoff_distance', 68000.)  # the stars are further off than that and stay clear; the hanging tower is not
    c.set_editor_property('fog_inscattering_luminance', ue.LinearColor(.026, .050, .112, 1))

    # Drifting blue motes
    ball = b.SHAPES['Sphere']
    t = []
    for _ in range(420):
        x, y = R(6600, 13000), R(-2600, 2600)
        s = R(.008, .024)
        t.append(ue.Transform(ue.Vector(x, y, max(0, g.ground(x, y)) + 30 + 700 * rng.random() ** 2), rot(), ue.Vector(s, s, s)))
    scatter(ball, 'Mote', 'Lighting', t, shadow=False)


def fill(color, strength, pitch, yaw):
    """Light from everywhere at once, so to say: no shadow, no highlight, nothing in the mist. It only keeps the dark sides of things readable."""
    lamp = b.register(actors.spawn_actor_from_class(ue.DirectionalLight, ue.Vector(0, 0, 3000), rot(0, pitch, yaw)), 'Fill', 'Lighting')
    c = lamp.get_component_by_class(ue.DirectionalLightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_intensity(strength)
    c.set_light_color(ue.LinearColor(*color, 1))
    c.set_cast_shadows(False)
    c.set_editor_property('specular_scale', 0.)
    c.set_editor_property('volumetric_scattering_intensity', 0.)
    c.set_editor_property('atmosphere_sun_light', False)
    return lamp


def cam(name, eye, target, focal):
    eye, target = ue.Vector(*eye), ue.Vector(*target)
    a = b.register(actors.spawn_actor_from_class(ue.CineCameraActor, eye,
                                                 ue.MathLibrary.find_look_at_rotation(eye, target)), name, 'Cameras')
    c = a.get_cine_camera_component()
    c.set_editor_property('current_focal_length', focal)
    focus = c.get_editor_property('focus_settings')
    focus.set_editor_property('focus_method', ue.CameraFocusMethod.DISABLE)
    c.set_editor_property('focus_settings', focus)


def build_extension():
    """The rest of the walk, from the opening view to the cleft. Runs last so the opening keeps its random layout."""
    fires = [(x, shore_y(x) + 140) for x in (11700, 13900)] + [(15500, shore_y(15500) + 900)]
    # A name ending in _Bare is shot without the Threshold folder: the place has to hold up on its own
    near = ((14750, shore_y(14750) + 230), (16900, MOUTH[1] + 60, 760), 17)
    far = ((13000, shore_y(13000) + 560), (MOUTH[0], MOUTH[1] + 260, 820), 19)
    views = {'Shot_S5_Bend': ((11000, shore_y(11000) + 330), (14000, shore_y(14000) + 150, 260), 20),
             'Shot_S6_Approach': far, 'Shot_S6_Approach_Bare': far, 'Shot_S7_Cleft': near, 'Shot_S7_Cleft_Bare': near}

    # Clear what the first pass scattered over the new set pieces and the walking line
    clear = [(x, y, 330) for x, y in fires] + [(MOUTH[0], MOUTH[1], 900)] + [(v[0][0], v[0][1], 380) for v in views.values()]
    for a in actors.get_all_level_actors():
        if not a.actor_has_tag(b.TAG):
            continue
        folder, p = str(a.get_folder_path()), a.get_actor_location()
        if folder in ('Siofra/Rocks', 'Siofra/Rubble'):
            on_path = 10700 < p.x < 16400 and p.y > g.river_y(p.x) and 200 < g.shore(p.x, p.y) < 620
            if on_path or p.x > 16500 or any(math.hypot(p.x - x, p.y - y) < r for x, y, r in clear):
                actors.destroy_actor(a)
        elif folder == 'Siofra/Colonnade' and p.x > 16400:  # these now lie inside the mountain
            actors.destroy_actor(a)
        elif folder == 'Siofra/Cavern' and p.x > dict(Ledge=15600, LedgeRock=15600, CaveWall=30000, FarWall=24000).get(str(a.get_actor_label()), 1e9):
            actors.destroy_actor(a)  # the mountains of cleft_mesh.py stand there
        elif folder == 'Siofra/Cavern' and p.x < 6800 and str(a.get_actor_label()) == 'CaveWall':
            actors.destroy_actor(a)  # and here the rock of realm_mesh.py

    for x, y in fires:
        fire(x, y)
    water_temple()
    threshold()

    # The last one has slid into the river, so it lies lower and points down
    for x, off, yaw, s, tip, lift in ((12450, 1150, 38, .85, 90, 80), (14250, 1250, -58, .8, 90, 80), (12950, -120, 74, .9, 99, 25)):
        y = shore_y(x) + off
        drum = place(G['SM_Drum'], 'Stone', 'Rubble', x, y, g.ground(x, y) + lift, rot(0, 0, yaw), s, 'FallenDrum')
        drum.set_actor_rotation(rot(tip + R(-3, 3), 0, yaw), False)

    def bank(lo, hi):
        return lambda x: g.river_y(x) + R(lo, hi)

    loose_stones(16000, 10600, 16700, bank(700, 3300))
    grass(130000, 10600, 16700, bank(900, 3300))
    ferns(130, (12500, 17500), 10600, 16700, bank(1200, 3000))
    for name, (eye, target, focal) in views.items():
        cam(name, (eye[0], eye[1], g.ground(*eye) + 165), target, focal)
    forest(fires + [FIRE])


# Where the visitor walks along the bank: the way of ASiofraJourney::WalkAlone in SiofraJourney.cpp
WALK = ((5600, -300), (6650, -300), (6900, -270), (7100, -170), (7300, 110), (7700, 460), (8400, 250), (9100, 230), (9900, 380), (10700, 330), (11300, 120), (11900, -270), (12600, -330),
        (13300, -500), (14000, -740), (14700, -960), (15300, -1190), (15800, -1400), (16700, -1770))


def forest(fires, giants=9, trees=62):
    """The trees of the two kilometres before (realm_wood.py) go on along this bank, so that both are one river: thick behind the colonnades, in groves between them, and
    nothing between the visitor and the blue gate."""
    dice = random.Random(77)                                # its own, or all that is scattered elsewhere would lie differently
    for name in ('Bark', 'Leaf'):
        M[name] = ue.load_asset('/Game/Journey/Fight/Materials/M_' + name)  # HOME in realm_paint.py
        if not M[name]:
            raise RuntimeError('run build_realm.py first: M_' + name)
    way = [(x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10) for (x0, y0), (x1, y1) in zip(WALK, WALK[1:]) for k in range(10)]
    full = [(x, y, 330.) for x, y in fires] + [(x, y, 230.) for x, y, _ in COLUMNS]
    for a in actors.get_all_level_actors():
        if a.actor_has_tag(b.TAG) and str(a.get_folder_path()) in ('Siofra/Rocks', 'Siofra/Rubble', 'Siofra/Temple') and isinstance(a, ue.StaticMeshActor):
            p, half = a.get_actor_bounds(False)
            if max(half.x, half.y) > 70:
                full.append((p.x, p.y, max(half.x, half.y) * .8))
    stand = {}

    def grow(many, kinds, sizes, near, far, foot, off_way, last, sink):
        done = 0
        for _ in range(many * 400):
            x, side = dice.uniform(5300, last), dice.choice((-1, 1))
            y = shore_y(x, side) + side * dice.uniform(near, far)
            size = dice.uniform(*sizes)
            if g.noise(x / 900., y / 900., 51) < (.42 if many > 20 else .2) or min(math.hypot(x - p, y - q) for p, q in way) < off_way:
                continue
            if any(math.hypot(x - p, y - q) < r + foot * size for p, q, r in full):
                continue
            kind = dice.choice(kinds)
            t = ue.Transform(ue.Vector(x, y, g.ground(x, y) - sink * size), rot(dice.gauss(0, 1.2), dice.gauss(0, 1.2), dice.uniform(0, 360)), ue.Vector(size, size, size))
            for mesh, paint in (('SM_PropWood', 'Bark'), ('SM_Leaf', 'Leaf')):
                if mesh + kind in G:
                    stand.setdefault((mesh + kind, paint), []).append(t)
            full.append((x, y, foot * size))
            done += 1
            if done == many:
                break
        return done
    big = grow(giants, 'AABBC', (.72, 1.1), 1500, 3700, 420., 1300., 14600, 40)
    small = grow(trees, 'DEF', (.65, 1.35), 60, 3300, 110., 430., 15500, 14)
    for (name, paint), t in sorted(stand.items()):
        c = scatter(G[name], paint, 'Forest', t)
        if paint == 'Leaf':
            c.set_editor_property('world_position_offset_disable_distance', 3500)
    ue.log('SIOFRA the bank has %d giants and %d trees' % (big, small))


MOUTH = (16710., -2060.)  # middle of the cleft


def along(points, step):
    """Points every `step` cm along a line, with the heading in degrees."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        size = math.hypot(x1 - x0, y1 - y0)
        for k in range(int(size / step)):
            t = (k + .5) * step / size
            yield x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, math.degrees(math.atan2(y1 - y0, x1 - x0))


def masonry(courses, line, high):
    """Two leaves of ashlar laid from the opening outwards. A stone stays only if the one below still carries it."""
    spots = list(along(line, 10))
    total = len(spots) * 10
    for leaf in (0, 1):
        below = [(0, total)]
        for row in range(high):
            cursor, kept = 0., []
            first = 'SM_AshlarB' if (row + leaf) % 2 else 'SM_AshlarA'
            while cursor < total - 240:
                name = first or ('SM_AshlarB' if rng.random() < .22 else 'SM_AshlarA')
                first = None
                width = 236 if name == 'SM_AshlarA' else 172
                mid = cursor + width / 2.
                cursor += width - 1
                left = (high + leaf) * (1 - .72 * mid / total) + 1.7 * g.noise(mid / 420., high, 3 + leaf)
                if row > left or not any(lo <= mid - width * .3 and mid + width * .3 <= hi for lo, hi in below):
                    continue
                if kept and abs(kept[-1][1] - (mid - width / 2.)) < 12:
                    kept[-1] = (kept[-1][0], mid + width / 2.)
                else:
                    kept.append((mid - width / 2., mid + width / 2.))
                x, y, yaw = spots[int(mid / 10)]
                a = math.radians(yaw)
                into = (math.sin(a), -math.cos(a)) if math.sin(a) > 0 else (-math.sin(a), math.cos(a))  # towards the rock
                d = 118 * leaf + R(-5, 5)
                courses[name].append(transform(G[name], x + into[0] * d, y + into[1] * d, -58 + row * 95 + R(-1, 1),
                                               rot(R(-.7, .7), R(-.5, .5), yaw + (180 if rng.random() < .5 else 0) + R(-1, 1)), 1.))
            below = kept


def water_temple():
    """Where the river leaves the mountain. People led it out through a hall; the mountain then came down on the hall.

    Nothing here knows about the boss: the place is meant to make sense with the Threshold folder hidden.
    """
    place_at_origin('SM_CleftR', 'CleftRock')
    place_at_origin('SM_CleftL', 'CleftRock')
    ring = place_at_origin('SM_CleftRing', 'FarRock')  # closes the valley on all other sides
    ring.static_mesh_component.set_cast_shadow(False)  # else the whole river lay in its shade

    # Paved way along the water, heaved and broken, that runs through the cleft and up to the road behind it (build_ancestor_road.py)
    way = [(14100, shore_y(14100) + 190), (15300, shore_y(15300) + 120), (16150, -1500), (16700, -1740), (17250, -1850), (18300, -1930), (19010, -1950)]
    stones = {'SM_PavingA': [], 'SM_PavingB': []}
    for lane in (-1, 0, 1):
        for x, y, yaw in along(way, 345):
            if rng.random() < (.42 if x < 15300 else .16 if x < 16600 else 0.):  # in the cleft nobody could climb out of the hole
                continue
            a = math.radians(yaw)
            px, py = x - math.sin(a) * lane * 318 + R(-22, 22), y + math.cos(a) * lane * 318 + R(-22, 22)
            z = max(g.ground(px, py) - 26, R(-30, -14)) + 68 * g.smooth(17750, 18900, px)
            name = rng.choice(sorted(stones))
            stones[name].append(transform(G[name], px, py, z, rot(R(-4, 4), R(-4, 4), yaw + R(-7, 7)), 1.))
    # What is left of the front wall on both sides of the opening: courses of ashlar running into the rock
    courses = {'SM_AshlarA': [], 'SM_AshlarB': []}
    for line, high in ((((16480, -1500), (16240, -820), (15960, -120)), 11), (((16560, -2680), (16330, -3560), (16080, -4300)), 8)):
        masonry(courses, line, high)
    for name, t in list(stones.items()) + list(courses.items()):
        scatter(G[name], 'Stone', 'Temple', t)

    # The hall's columns, half swallowed; the lintel came down between the walls and stuck
    for name, x, y, z, s, tip, turn in (('SM_ColumnA', 16560, -1370, -60, .60, 2.5, 200), ('SM_ColumnBrokenA', 16620, -2760, -80, .74, 4, 60),
                                        ('SM_ColumnB', 17080, -1590, -60, .60, 3, 270), ('SM_ColumnBrokenB', 16080, -3380, 20, .7, 5, 140)):
        place(G[name], 'Stone', 'Temple', x, y, z, rot(tip * math.sin(math.radians(turn)), tip * math.cos(math.radians(turn)), 0), s, 'HallColumn')
    place(G['SM_Lintel'], 'Stone', 'Temple', 16760, -2060, 1330, rot(8, 17, 86), .56, 'WedgedLintel')
    place(G['SM_Lintel'], 'Stone', 'Temple', 16130, -2330, -95, rot(-11, 9, 38), .5, 'SunkenLintel')

    # Starlight that comes down over the river; without it the shaded side of the wall is a black hole
    for x, y, z, power, yaw in ((14300, -3000, 3300, 620, 18), (18300, -1950, 3300, 60, 180)):
        lamp = b.register(actors.spawn_actor_from_class(ue.SpotLight, ue.Vector(x, y, z), rot(0, -32 if power > 100 else -85, yaw)), 'StarFill', 'Lighting')
        c = lamp.spot_light_component
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
        c.set_intensity(power)
        c.set_light_color(ue.LinearColor(.42, .62, 1, 1))
        c.set_attenuation_radius(6500)
        c.set_editor_property('inner_cone_angle', 20.)
        c.set_editor_property('outer_cone_angle', 62.)
        c.set_source_radius(260)
        c.set_editor_property('specular_scale', 0.)
        c.set_editor_property('volumetric_scattering_intensity', .5)

    # Fallen rock and masonry: a skirt that hides where cliff meets ground, thinning out towards the visitor
    for side in 'RL':
        for x, y, nx, ny, past in cm.outline(side, 150):
            if past > 250:
                continue
            for _ in range(3):
                d = 40 + 620 * rng.random() ** 2.2
                px, py = x + nx * d + R(-90, 90), y + ny * d + R(-90, 90)
                if side == 'R' and math.hypot(px - 16400, py + 1640) < 330:
                    continue  # leave the way in open
                s = (.25 + 1.9 * rng.random() ** 2) * (1 - .6 * d / 660)
                place(rng.choice(S['rock_moss_set_01']), 'rock_moss_set_01', 'Temple', px, py, max(g.ground(px, py), -110) - 55 * s,
                      rot(R(-25, 25), R(-25, 25), R(0, 360)), s, 'FallenRock')
    for _ in range(46):
        x, y = R(15000, 16700), R(-4000, -200)
        if any(math.hypot(x - px, y - py) < 300 for px, py, _ in along(way, 200)):
            continue
        name = rng.choice(('SM_AshlarA', 'SM_AshlarB', 'SM_BlockA', 'SM_BlockB', 'SM_BlockC'))
        place(G[name], 'Stone', 'Temple', x, y, max(g.ground(x, y), -90) - R(10, 40), rot(R(-28, 28), R(-28, 28), R(0, 360)), R(.85, 1.15), 'FallenBlock')


def threshold():
    """A doorway across the cleft, filled with blue mist. Whoever passes it makes the mist go out; the road behind it belongs to the same place."""
    kept = b.TAG, b.MAP, b.MATS
    import build_gate  # it sets these for levels of its own
    b.TAG, b.MAP, b.MATS = kept
    x, y = cm.GATE_AT
    build_gate.blue(G, M['GateStone'], x, y)
    # Drops that have let go of the river and drift towards it
    t = []
    for _ in range(260):
        f = rng.random() ** 1.6
        s = R(.012, .04)
        t.append(ue.Transform(ue.Vector(x - 30 - 1500 * f, y + R(-330, 330) * (1 + f), 6 + 900 * rng.random() ** 2 * (1 - .7 * f)), rot(),
                              ue.Vector(s, s, s * R(1, 2.4))))
    scatter(b.SHAPES['Sphere'], 'Mote', 'Threshold', t, shadow=False)


def build_cameras():
    x, y = EYE
    cam('Shot_S1_River', (x, y, g.ground(x, y) + 165), (x + 4000, y - 60, 480), 20)
    x2, y2 = 7500, shore_y(7500) + 40
    cam('Shot_S2_Shore', (x2, y2, g.ground(x2, y2) + 55), (x2 + 700, y2 + 230, 40), 28)
    x3, y3 = 7700, 900
    cam('Shot_S3_Column', (x3, y3, g.ground(x3, y3) + 160), (8850, g.river_y(8850) + 2500, 300), 24)
    fx, fy = FIRE
    cx, cy = KEEP_CLEAR[-1]
    cam('Shot_S4_Fire', (cx, cy, g.ground(cx, cy) + 150), (fx, fy, g.ground(fx, fy) + 300), 22)
    b.register(actors.spawn_actor_from_class(ue.PlayerStart, ue.Vector(x, y, g.ground(x, y) + 120)), 'PlayerStart', 'Gameplay')


def load_scans():
    return {n: load_all('%s/Models/%s' % (PH, n), ue.StaticMesh) for n in
            ('coastal_cliff_02', 'mountainside', 'boulder_01', 'rock_moss_set_01', 'rock_moss_set_02', 'fern_02', 'grass_bermuda_01')}


if __name__ == '__main__':  # build_boss.py imports the helpers above
    b.open_level()
    G = import_generated()
    S = load_scans()
    b.M = M = build_materials()
    EYE = (6300, shore_y(6300) + 130)
    FIRE = (9050, shore_y(9050) + 120)  # far enough for the flame's reflection to stay inside Shot_S1
    KEEP_CLEAR = (EYE, (7500, shore_y(7500) + 40), (7700, 900), FIRE, (FIRE[0] - 930, FIRE[1] + 160))
    for step in (build_ground, build_cavern, build_columns, build_rocks, build_plants, build_fire, build_light, build_cameras,
                 build_extension):
        step()
        ue.log('SIOFRA step done: ' + step.__name__)
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + b.MAP)
    ue.log('SIOFRA slice saved, actors: %d' % len(actors.get_all_level_actors()))
