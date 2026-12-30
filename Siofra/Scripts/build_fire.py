"""What burns: the orange fire on the pillars and the blue one round the remains. Used by build_slice.py and build_ancestor_road.py inside Unreal Editor 5.6;
run by itself it only makes the two materials anew, after a change of colour.

Both are films of a fluid that really was computed (fire_sim.cpp, make_fire.ps1). A picture of such a film stands upright in the air and turns towards the lens;
a few of them behind each other, each at another moment, make one fire. All pictures of one fire are drawn at once on the walls of one box, so that
solid things can cut into them softly. They cover what lies behind them a little and are not simply added to it: added, all folds melt into one white blot.
In the pictures red is how much light there is, green how hot it is, blue how much it hides, alpha the thin bright folds.
"""
import hashlib
import sys

import unreal as ue

ROOT = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())
sys.path.insert(0, ROOT + 'Scripts')
import build_blockout as b  # noqa: E402

HOME = '/Game/Slice/Fire'
BOX = (250., 250., 460.)        # cm, round one orange fire; it stands on the lower side of it
BLUE_BOX = (760., 760., 600.)
assets, node = b.assets, b.node

# x, y, height above the lower side of the box; width and height of the picture; moment (0 to 1), which film (0 or 1; below zero: mirrored), strength
ORANGE = ((-12., 8., 0., 150., 330., 0., 1, .70), (10., -6., 0., 128., 255., .41, -2, 1.))
BLUE = ((60., 5., 0., 430., 350., .00, 1, .62), (-55., -128., 0., 250., 200., .37, -2, .95), (-50., 124., 0., 260., 215., .71, 2, 1.),
        (-30., 22., 14., 300., 270., .19, -1, .62), (95., 78., 0., 330., 420., .55, 1, .50), (20., 46., 165., 290., 270., .83, -2, .60), (5., -86., 120., 220., 220., .28, 2, .42))

CARDS = """
struct F {
  float4 one(Texture2D t,SamplerState s,float2 u,float f,float lod){ f=fmod(f,64.); return t.SampleLevel(s,(float2(fmod(f,8.),floor(f/8.))+clamp(u,.006,.994))/8.,lod); }
  float4 film(Texture2D t,SamplerState s,float2 u,float f,float lod){ float i=floor(f); return lerp(one(t,s,u,i,lod),one(t,s,u,i+1.,lod),f-i); }
} f;
if(S>0.) return float4(0,0,0,0);  // only the far walls of the box carry the picture
float3 o=C-O+float3(0,0,%(high)f), d=normalize(W-C), sum=0;
float reach=length(W-C)*SD/max(PD,1.), see=1.;
float px=2./(ResolvedView.ViewToClip[1][1]*ResolvedView.ViewSizeAndInvSize.y);  // how wide a pixel is one centimetre away
float own=frac(dot(O.xy,float2(.0137,.0071)))*64.;  // no two fires burn alike
const float4 at[%(n)d]={%(at)s};
const float4 how[%(n)d]={%(how)s};
for(int i=0;i<%(n)d;i++){
  float2 n=o.xy-at[i].xy; n/=max(length(n),1.);
  float t=dot(at[i].xy-o.xy,n)/min(dot(d.xy,n),-.001);
  if(t<2.||t>reach) continue;
  float3 q=o+d*t;
  float2 u=float2(dot(q.xy-at[i].xy,float2(-n.y,n.x))/at[i].w*sign(how[i].z)+.5,1.-(q.z-at[i].z)/how[i].x);
  if(abs(u.x-.5)>.5||abs(u.y-.5)>.5) continue;
  float lod=log2(max(1.,t*px*512./how[i].x)), when=T*%(pace)f+how[i].y*64.+own;
  float4 a;
  if(abs(how[i].z)<1.5) a=f.film(A,ASampler,u,when,lod); else a=f.film(B,BSampler,u,when,lod);
  float k=how[i].w*saturate((reach-t)/%(soft)f)*saturate((t-30.)/90.), up=1.-u.y; float3 c=0;
  %(paint)s
  sum+=c*k; see*=1.-saturate(k*a.b*%(cover)f);
}
return float4(sum,1.-see);"""

# Red at the rim, yellow only where it is hottest, and the folds a little brighter than what lies between them
WARM = """k*=smoothstep(0.,.035,up);
  float3 glow=lerp(float3(.50,.022,.002),float3(1.,.135,.012),smoothstep(.10,.55,a.g)); glow=lerp(glow,float3(1.,.40,.085),smoothstep(.55,1.,a.g));
  c=glow*a.r*(.30+1.55*a.a)*2.5;"""
# Teal, the folds nearly white; what floats above the others has no foot
COLD = """k*=(at[i].z>60.)?smoothstep(1.,.30,length((u-.5)*2.)):smoothstep(0.,.05,up);
  k*=1.+1.2*Lit;
  c=(lerp(float3(.001,.030,.048),float3(.012,.165,.225),smoothstep(.15,.85,a.g))*a.r*.72+float3(.130,.560,.700)*pow(a.a,2.1)*.66)*(1.+2.6*Lit*Lit);"""


def picture(name):
    """One of the films as a texture; brought in again only if it was computed anew."""
    path, target = ROOT + 'SourceAssets/generated/fire/%s.tga' % name, HOME + '/' + name
    with open(path, 'rb') as f:
        digest = hashlib.md5(f.read()).hexdigest()
    t = ue.load_asset(target) if assets.does_asset_exist(target) else None
    if t and assets.get_metadata_tag(t, 'source_md5') == digest:
        return t
    job = ue.AssetImportTask()
    for k, v in dict(filename=path, destination_path=HOME, destination_name=name, automated=True, replace_existing=True, save=False, async_=False).items():
        job.set_editor_property(k, v)
    b.tools.import_asset_tasks([job])
    t = ue.load_asset(target)
    for k, v in dict(srgb=False, compression_settings=ue.TextureCompressionSettings.TC_BC7, virtual_texture_streaming=False, never_stream=True,
                     address_x=ue.TextureAddress.TA_CLAMP, address_y=ue.TextureAddress.TA_CLAMP).items():
        t.set_editor_property(k, v)
    assets.set_metadata_tag(t, 'source_md5', digest)
    assets.save_loaded_asset(t, False)
    ue.log('SIOFRA film of a fire: %s' % name)
    return t


def fire(title, films, box, cards, paint, pace, soft, cover, lit=None):
    """films: the two views of one fire; pace: pictures a second; soft: cm in front of something solid over which it fades; cover: how much it hides."""
    m = b.new_material(title, unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ALPHA_COMPOSITE)
    m.set_editor_property('disable_depth_test', True)  # solid things are met on the way, see reach
    m.set_editor_property('use_translucency_vertex_fog', False)
    pins = {'W': node(m, 'WorldPosition'), 'C': node(m, 'CameraPositionWS'), 'O': node(m, 'ObjectPositionWS'), 'S': node(m, 'TwoSidedSign'),
            'SD': node(m, 'SceneDepth'), 'PD': node(m, 'PixelDepth'), 'T': node(m, 'Time')}
    for pin, name in zip('AB', films):
        pins[pin] = node(m, 'TextureObject', texture=picture(name), sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    if lit:
        pins['Lit'] = lit(m)
    rows = dict(at=','.join('float4(%.1f,%.1f,%.1f,%.1f)' % c[:4] for c in cards), how=','.join('float4(%.1f,%.3f,%.1f,%.3f)' % c[4:] for c in cards))
    n = b.custom(m, CARDS % dict(rows, n=len(cards), high=box[2] / 2, pace=pace, soft=soft, cover=cover, paint=paint), pins)
    n.set_editor_property('output_type', ue.CustomMaterialOutputType.CMOT_FLOAT4)
    for pin, on in (('MP_EMISSIVE_COLOR', dict(r=True, g=True, b=True, a=False)), ('MP_OPACITY', dict(r=False, g=False, b=False, a=True))):
        part = node(m, 'ComponentMask', **on)
        if not b.mel.connect_material_expressions(n, '', part, ''):
            raise RuntimeError('cannot connect the mask of ' + title)
        b.out(part, pin)
    return b.finish(m)


def orange():
    return fire('M_Flame', ('T_FlameA', 'T_FlameB'), BOX, ORANGE, WARM, 27., 22., .62)


def blue(lit):
    """lit: makes the node that reads how far the fire has flared up."""
    return fire('M_SkullFire', ('T_SpiritA', 'T_SpiritB'), BLUE_BOX, BLUE, COLD, 21., 34., .24, lit)


def stand(name, mat, folder, at, box):
    """The box of a fire whose foot is at this place."""
    a = b.put('Cube', mat, folder, (at[0], at[1], at[2] + box[2] / 2), box, label=name, shadow=False)
    a.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    return a


if __name__ == '__main__':
    b.MATS = '/Game/Slice/Materials'
    orange()
    import build_ancestor as k  # it sets the folder of its own materials
    blue(lambda m: k.now(m, 'Lit'))
    ue.log('SIOFRA fires made')
