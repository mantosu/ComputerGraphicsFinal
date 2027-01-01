"""Build L_SiofraAncestor: the marsh under the river where the Ancestor Spirit stands in green mist. Run inside Unreal Editor 5.6.

Follows Elden Ring: dark fur, antlers whose ends burn blue-white, flat mud and still water, a bright band of mist along the horizon.
Filmed here are the last seven shots of ancestor_cue.py; build_ancestor_road.py makes the levels of the others with the tools of this file.
Needs stag_rig.py write, make_slice_meshes.py SM_Marsh* SM_Tooth*, and the materials that build_slice.py makes. A level of its own; opens no other.
"""
import json
import math
import random
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import ancestor_cue as cue  # noqa: E402
import build_stag as t  # noqa: E402
import marsh_mesh as mm  # noqa: E402

b, s, i = t.b, t.s, t.i
b.TAG = 'siofra_marsh'
b.MAP = '/Game/Maps/L_SiofraAncestor'
b.MATS = i.HOME + '/Materials'
SLICE_MATS = '/Game/Slice/Materials/'
assets, actors, rot, V, node, custom, out, finish, sample = b.assets, b.actors, s.rot, ue.Vector, b.node, b.custom, b.out, b.finish, s.sample
rng = s.rng = random.Random(77)
R = s.R = rng.uniform
FPS, TALL = t.FPS, t.TALL
CUTS = cue.frames('Ancestor')  # {shot: (first frame, the one after its last)}
t.END = CUTS['Gaze'][1]
GLOW = (.42, .86, 1.)      # what the antlers give off
MIST = (.034, .172, .170)  # the air at the horizon
HALO = 1350.               # cm, the ball of lit air round the antlers

NOISE = """
struct F {
  float h(float3 p){ p=frac(p*.3183+.1); p*=17.; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ return .5*n(p)+.27*n(p*2.1+3.)+.15*n(p*4.3+7.)+.08*n(p*8.7+1.); }
} f;
"""


# ---------------------------------------------------------------- materials
def hide():
    """Shadow Stag's own colours, darker and greener."""
    m = b.new_material('M_AncestorHide')
    m.set_editor_property('used_with_skeletal_mesh', True)
    pic = i.textures()
    uv = node(m, 'TextureCoordinate')
    col, rough = sample(m, pic['basecolor'], uv), sample(m, pic['roughness'], uv, 'MASKS')
    out(custom(m, 'float l=dot(C.rgb,float3(.3,.59,.11)); return lerp(l.xxx,C.rgb,.35)*float3(1.15,1.36,1.28)+.006;', {'C': col}), 'MP_BASE_COLOR')
    out(sample(m, pic['normal'], uv, 'NORMAL'), 'MP_NORMAL')
    out(custom(m, 'return clamp(T.r,.45,1.);', {'T': rough}, scalar=True), 'MP_ROUGHNESS')
    return finish(m)


def antler():
    """Weathered bone, grey-green; the light breaks through in patches, on the upper sides, and most of all at the ends.
    The three uv sets hold (x, z), (light, y), (groove, along): see stag_antlers.py."""
    m = b.new_material('M_AncestorAntler')
    m.set_editor_property('used_with_skeletal_mesh', True)
    pins = {k: node(m, 'TextureCoordinate', coordinate_index=n) for n, k in enumerate(('A', 'B', 'C'))}
    pins['Lit'] = now(m, 'Lit')
    code = NOISE + 'float3 p=float3(A.x,B.y,A.y)*100.; float g=B.x, dent=C.x;\n'
    out(custom(m, code + """
float age=f.fbm(p*.33), fine=f.fbm(p*float3(2.6,2.6,1.1));
float3 c=lerp(float3(.012,.017,.015),float3(.070,.086,.076),smoothstep(.32,.66,age*.6+fine*.4));  // dark: the lamps that stand for its glow are close by
return c*(1.-.80*dent)*lerp(.6,1.15,fine);""", pins), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.62), 'MP_ROUGHNESS')
    out(custom(m, code + """
float patch_=f.fbm(p*.085+float3(0,0,T*.03)), vein=f.fbm(p*float3(.9,.9,.45)+7.);
float lit=smoothstep(.50,.66,patch_+g*.10+(vein-.5)*.22)*(.30+.70*g);
float shape=lerp(.10,1.,smoothstep(-.30,.80,N.z))*lerp(1.3,.8,saturate(dot(N,V)));
float e=(.010+.95*lit+.26*pow(g,5.))*lerp(.30,1.30,smoothstep(.3,.7,vein))*(1.-.85*dent)*shape*(.92+.08*sin(T*1.15+g*3.))*(1.+1.5*Lit)+Lit*.10*g;
return float3(%f,%f,%f)*e*.62+float3(.85,.97,1.)*pow(e,2.4)*.42;""" % GLOW,
               dict(pins, T=node(m, 'Time'), N=node(m, 'PixelNormalWS'), V=node(m, 'CameraVectorWS'))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def coat():
    """Locks: near black at the root, lichen grey at the ends, their ends moving a little in the damp air."""
    m = b.new_material('M_AncestorCoat', two_sided=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    uv = node(m, 'TextureCoordinate')
    out(custom(m, """
float far=saturate(U.y*50./20.);
float3 c=lerp(float3(.014,.018,.018),lerp(float3(.072,.090,.082),float3(.150,.158,.130),U.x),far*far);
return c*lerp(.65,1.25,frac(U.x*13.7));""", {'U': uv}), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.72), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.3), 'MP_SPECULAR')
    out(custom(m, """
float cm=U.y*50.*%f, a=pow(cm/60.,1.7)*7.;
float w=T*1.25+U.x*5.;
return float3(sin(w+P.y*.013),cos(w*.83+P.x*.011),.25*sin(w*1.7))*a;""" % TALL, {'U': uv, 'T': node(m, 'Time'), 'P': node(m, 'WorldPosition')}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def halo():
    """Mist lit from inside: brightest in the middle, nothing at the edge."""
    m = b.new_material('M_AntlerHalo', unlit=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('two_sided', True)
    m.set_editor_property('disable_depth_test', True)
    out(custom(m, """
if(S>0.) return 0.;  // drawn on the far half of the ball, so that the lens may be inside it
float3 d=W-C, p=C-O; float R=%f, dd=dot(d,d), m=-dot(p,d)/dd, c=dot(p,p)-R*R;
float h=m*m-c/dd; if(h<=0.) return 0.;
h=sqrt(h);
float a=max(m-h,0.), z=max(m+h,1e-4), solid=SD/max(PD,1.);
float deep=saturate(1.-dot(p+d*max(m,0.),p+d*max(m,0.))/(R*R));  // 1 through the middle, 0 at the rim
return float3(%f,%f,%f)*deep*deep*.014*saturate((min(z,solid)-a)/max(2.*h,1e-4))*(.9+.1*sin(T*1.15))*(1.+1.1*Lit);""" % ((HALO / 2 * .985,) + GLOW),
               {'W': node(m, 'WorldPosition'), 'C': node(m, 'CameraPositionWS'), 'O': node(m, 'ObjectPositionWS'), 'S': node(m, 'TwoSidedSign'), 'SD': node(m, 'SceneDepth'),
                'PD': node(m, 'PixelDepth'), 'T': node(m, 'Time'), 'Lit': now(m, 'Lit')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


SKY = NOISE + """
float3 d=-normalize(V);
float up=max(d.z,0.);
float ahead=.5+.5*d.x/max(length(d.xy),.001);
float roll=f.fbm(float3(d.xy*3.2,d.z*7.+T*.012)+f.fbm(d*5.+T*.01)*.8);
float band=(.74*exp(-pow(up/.125,1.1))+.26*exp(-pow(up/.42,1.4)))*lerp(.42,1.,ahead*ahead);  // in both pictures of the original it is bright only low down
band*=1.+Round*exp(-up/.10)*(1./lerp(.42,1.,ahead*ahead)-1.);  // once one may turn round, the horizon is as bright on all sides as the fog before it
float3 low=float3(%f,%f,%f)*1.15, high=float3(.0036,.0205,.0225);
float3 air=lerp(high,low,band)*lerp(.78,1.20,roll);
""" % MIST


def sky():
    m = b.new_material('M_MarshSky', unlit=True, two_sided=True)
    out(custom(m, SKY + 'return air;', {'V': node(m, 'CameraVectorWS'), 'T': node(m, 'Time'), 'Round': now(m, 'Round')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def clock():
    """What materials can read of the film: Now, its own time (the renderer's clock also counts the frames it warms up with), and Lit, how far
    the light in the antlers has risen. Blue is 1 as long as the blue gate is shut (build_gate.py). Round is 0 in the film and 1 once one walks in the marsh, see SKY."""
    path = i.HOME + '/MPC_Ancestor'
    c = ue.load_asset(path) if assets.does_asset_exist(path) else b.tools.create_asset(
        'MPC_Ancestor', i.HOME, ue.MaterialParameterCollection, ue.MaterialParameterCollectionFactoryNew())
    rows = list(c.get_editor_property('scalar_parameters'))
    have = [str(p.get_editor_property('parameter_name')) for p in rows]
    for name, value in (('Now', 0.), ('Lit', 0.), ('Blue', 1.), ('Round', 0.)):
        if name not in have:
            p = ue.CollectionScalarParameter()
            p.set_editor_property('parameter_name', name)
            p.set_editor_property('default_value', value)
            rows.append(p)
    if len(rows) > len(have):
        c.set_editor_property('scalar_parameters', rows)
        assets.save_loaded_asset(c, False)
    return c


def now(m, name='Now'):
    n = node(m, 'CollectionParameter', collection=clock())
    n.set_editor_property('parameter_name', name)
    return n


def hoofprints(shot):
    """(second, x, y, strength) of every hoof that comes down or leaves the bottom in a shot; also some just before it."""
    with open(t.SAVED + 'Stag/steps.json') as f:  # written by stag_steps.py
        d = json.load(f)
    (lo, hi), pace = CUTS[shot], d['seconds'] / i.RATE
    res = []
    for k in range(-2, int((hi - lo) / FPS / pace) + 1):
        for sec, x, y, power in d['steps']:
            at = k * pace + sec / i.RATE  # seconds into the shot
            if at * FPS > hi - lo:
                continue
            px, py, yaw = walked(shot, at)
            c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            x1, y1 = x * TALL, -y * TALL
            res.append((lo / FPS + at, px + x1 * c - y1 * n, py + x1 * n + y1 * c, power))
    return res


def water():
    """The river's water, with a ring spreading from every hoof."""
    m = s.water_material('M_MarshWater', haze=tuple(.15 * c for c in MIST))
    pos, time = node(m, 'WorldPosition'), node(m, 'Time')
    waves = [sample(m, s.tex('brown_mud_nor_dx'), s.custom2(m, 'return P.xy/%f+T*float2(%f,%f);' % w, {'P': pos, 'T': time}), 'NORMAL')
             for w in ((900., .012, .004), (330., -.02, .011), (1500., -.006, .009))]
    for w, blur in zip(waves, (3.5, 3.5, 3.)):  # the picture is one of mud: its finest grain glitters on water like noise, only the soft shapes are waves
        w.set_editor_property('mip_value_mode', ue.TextureMipValueMode.TMVM_MIP_BIAS)
        w.set_editor_property('const_mip_value', blur)
    # No mirror: in the original the water is dark near the lens, for its ripples show the roof. The small ones only where the lens can tell them apart
    code = 'float2 slope=A.xy*.26+D.xy*.22+B.xy*.20*saturate(1.35-length(P-C)/2400.);\n'
    for shot in ('Walk', 'Over'):  # in Marsh it is too far away
        rows = hoofprints(shot)
        code += """
if(Now>=%f && Now<%f){
  float4 e[%d]={%s};
  for(int k=0;k<%d;k++){
    float dt=Now-e[k].x; float2 d=P.xy-e[k].yz; float r=length(d);
    if(dt>0. && dt<2.6 && r<260.){
      float x=r-84.*dt, w=22.+22.*dt;  // half a metre from crest to crest: shorter ones vanish at this flat angle
      slope+=d/max(r,1.)*cos(x*.12)*exp(-x*x/(w*w))*exp(-dt*1.05)*e[k].w*.30*saturate(r/14.);
    }
  }
}""" % (CUTS[shot][0] / FPS - .001, CUTS[shot][1] / FPS, len(rows), ','.join('float4(%.3f,%.1f,%.1f,%.1f)' % r for r in rows), len(rows))
    out(custom(m, code + '\nreturn normalize(float3(slope,1.));', {'A': waves[0], 'B': waves[1], 'D': waves[2], 'P': pos, 'C': node(m, 'CameraPositionWS'), 'Now': now(m)}), 'MP_NORMAL')
    # The engine's reflections skip translucent things, so the water looks for the blue fire itself, along the mirrored line of sight
    steps = 16
    out(custom(m, NOISE + """
float3 seen=float3(%f,%f,%f)*pow(1.-saturate(V.z),4.);
if(Lit<.004) return seen;
float2 tilt=(A.xy*.055+B.xy*.04)*1.6;
float3 box=float3(%f,%f,%f)*.5, d=normalize(float3(-V.xy+tilt,max(V.z,.02)));
d+=step(abs(d),1e-4)*2e-4;
float3 o=P-float3(%f,%f,%f), a=(-box-o)/d, b=(box-o)/d, lo=min(a,b), hi=max(a,b);
float t0=max(0.,max(lo.x,max(lo.y,lo.z))), t1=min(hi.x,min(hi.y,hi.z));
if(t1<=t0) return seen;
float dt=(t1-t0)/%d., see=1.; float3 sum=0;
for(int i=0;i<%d;i++){
  float3 q=o+d*(t0+(i+.5)*dt), c=0; float k=0;
  %s
  float left=exp(-max(k,0.)*dt/%f);
  sum+=see*(1.-left)*c; see*=left;
}
return seen+sum*(.03+.97*pow(1.-saturate(V.z),4.));""" % (tuple(.15 * c for c in MIST) + SPIRIT_FIRE + FIRE_AT + (steps, steps, SPIRIT, SPIRIT_THICK)),
               {'A': waves[0], 'B': waves[1], 'P': pos, 'V': node(m, 'CameraVectorWS'), 'T': time, 'Lit': now(m, 'Lit')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def ground(title='M_MarshGround', still=1., gain=1.):
    """Silt that is a mirror where it is lowest and grows moss where it stays above the water. still: 0 for wet mud without any mirror."""
    m = b.new_material(title)
    m.set_editor_property('used_with_nanite', True)
    pins = {'P': node(m, 'WorldPosition')}
    fine, mossy, big = s.scaled_uv(m, 1 / 2.9), s.scaled_uv(m, 1 / 2.3), s.scaled_uv(m, 1 / 13.)
    mud, look = sample(m, s.tex('brown_mud_Diffuse'), fine), sample(m, s.tex('mossy_rock_Diffuse'), mossy)
    nm, nr = sample(m, s.tex('brown_mud_nor_dx'), fine, 'NORMAL'), sample(m, s.tex('mossy_rock_nor_dx'), mossy, 'NORMAL')
    pins['H'] = sample(m, s.tex('brown_mud_Displacement'), fine, 'MASKS')
    pins['K'] = sample(m, s.tex('mossy_rock_Displacement'), mossy, 'MASKS')
    pins['A'] = sample(m, s.tex('brown_mud_Displacement'), big, 'MASKS')
    code = """
float z=P.z+(H.r-.45)*4.;
float wet=1.-smoothstep(2.5,8.5,z-(A.r-.45)*9.);
float moss=smoothstep(.42,.62,K.r*.55+A.r*.55)*smoothstep(1.5,5.5,z);
float pool=smoothstep(3.6,1.4,z);
"""
    out(custom(m, code + """
float3 c=dot(D.rgb,float3(.3,.59,.11))*float3(.60,.70,.62)*.62;
c=lerp(c,lerp(float3(.012,.020,.012),float3(.060,.084,.040),K.r)*(.5+1.2*dot(E.rgb,float3(.3,.59,.11))*2.),moss*.85);
return c*lerp(1.,.42,wet)*%f;""" % gain, dict(pins, D=mud, E=look)), 'MP_BASE_COLOR')
    out(custom(m, code + 'return lerp(lerp(.88,.30,wet*(1.-.6*moss)),%f,pool);' % (.34 - .29 * still), pins, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + 'return lerp(.05,.5,pool);', pins, scalar=True), 'MP_SPECULAR')  # else the banks shine as white as snow against the light
    out(custom(m, code + 'float3 n=normalize(float3(lerp(N.xy,M.xy*1.3,moss),1.)); return normalize(lerp(n,float3(0,0,1),pool*%f));' % (.9 * still), dict(pins, N=nm, M=nr)), 'MP_NORMAL')
    return finish(m)


def tooth():
    """Stalactites: they are only ever seen against the light, as shapes a little darker than the air behind them; any lamp would draw a bright wire
    along their edge, and the engine's fog, which is as bright up there as at the horizon, would make them lighter than the sky. So each of them shows
    the sky itself, darkened: less the further off it is, and not at all where it grows out of the murk."""
    m = b.new_material('M_Tooth', unlit=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('use_translucency_vertex_fog', False)
    out(custom(m, SKY + """
float away=length(P-C), root=900.+1.05*away;
float seen=lerp(.36,.12,saturate((away-2200.)/5800.))*smoothstep(root*.90,root*.45,P.z);
return air*(1.-seen*lerp(.72,1.15,f.fbm(float3(P.xy/45.,P.z/500.))));""", {'V': node(m, 'CameraVectorWS'), 'T': node(m, 'Time'), 'P': node(m, 'WorldPosition'), 'C': node(m, 'CameraPositionWS'), 'Round': now(m, 'Round')}),
        'MP_EMISSIVE_COLOR')
    out(node(m, 'Constant', r=1.), 'MP_OPACITY')
    return finish(m)


def cloth(title, color, rough, hooded=False):
    """What the visitor wears. uv is (round the body, metres above the ground): woven wool, faded where it is rubbed, and mud at the hem. From uv.x = 10 on it is
    the sword at their side (sword() in visitor_rig.py): 10 leather of the scabbard, 12 bronze, 14 the bound grip and the straps."""
    m = b.new_material(title, two_sided=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv = node(m, 'TextureCoordinate')
    code = NOISE + """
float sword=step(5.,U.x), kind=floor((U.x-10.)*.5+.01), metal=sword*step(.5,kind)*step(kind,1.5);
float worn=f.fbm(float3(U.x*9.,U.y*3.,2.)), fleck=f.fbm(float3(U.x*4.+3.,U.y*2.2,9.)), rub=f.fbm(float3(U.x*7.,U.y*31.,kind*5.));
float2 weave=float2(f.n(float3(U.x*330.,U.y*52.,5.)),f.n(float3(U.x*56.,U.y*300.,8.)))-.5;  // threads, none like the next: an even grid shimmers from afar
"""
    out(custom(m, code + """
float close=smoothstep(240.,90.,D);  // right before the lens one sees the single threads
weave=lerp(weave,.45*weave+1.1*(float2(f.n(float3(U.x*760.,U.y*95.,15.)),f.n(float3(U.x*85.,U.y*620.,18.)))-.5),close);
float3 dye=float3(%f,%f,%f), pale=lerp(dot(dye,float3(.3,.59,.11)).xxx*1.2,dye*1.15,.72);
float3 c=lerp(dye*.62,pale,smoothstep(.34,.70,worn))*(1.+.26*(weave.x+weave.y));
c*=lerp(1.,.80,smoothstep(.46,.78,fleck));                                       // damp and old stains
c=lerp(c,float3(.034,.030,.022),.8*smoothstep(.66,.30,U.y+.30*(worn-.5)));         // mud
c*=1.+.45*pow(1.-saturate(abs(dot(normalize(N),V))),2.5);                        // the fuzz of the wool catches the light along its folds
float3 hide=lerp(float3(.016,.010,.007),float3(.085,.048,.026),smoothstep(.45,.75,rub));
float3 bronze=lerp(float3(.070,.075,.052),float3(.52,.37,.19),smoothstep(.34,.62,rub));
c*=lerp(%f,1.,smoothstep(.01,.16,U.y));                                         // the inside of the hood has U.y=0 (visitor_rig.py): no fire shall show a face of cloth there
return lerp(c,lerp(hide,bronze,metal),sword);""" % (*color, .03 if hooded else 1.), {'U': uv, 'D': node(m, 'PixelDepth'), 'N': node(m, 'VertexNormalWS'), 'V': node(m, 'CameraVectorWS')}), 'MP_BASE_COLOR')
    out(custom(m, code + 'return lerp(%f,lerp(.62,.36,metal)+.25*(rub-.5),sword);' % rough, {'U': uv}, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + 'return metal*smoothstep(.30,.55,rub);', {'U': uv}, scalar=True), 'MP_METALLIC')
    out(custom(m, 'return lerp(.12,.42,step(5.,U.x));', {'U': uv}, scalar=True), 'MP_SPECULAR')  # wool does not shine
    return finish(m)


def leather():
    """The glove of reach_rig.py: greased leather, dark in its creases and seams, lighter and smoother where it is rubbed.
    The three uv sets hold (x, z), (hollow, y), (worn, 0) of the hand at rest, in metres."""
    m = b.new_material('M_VisitorGlove')
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('tangent_space_normal', False)
    pins = {k: node(m, 'TextureCoordinate', coordinate_index=n) for n, k in enumerate(('A', 'B', 'C'))}
    code = NOISE + 'float3 p=float3(A.x,B.y,A.y)*100.; float dent=saturate(B.x), worn=saturate(C.x);\nfloat age=f.fbm(p*.42), fine=f.fbm(p*2.6+9.);\n'
    out(custom(m, code + """
float rub=saturate(worn*.9+(fine-.5)*.45+(age-.5)*.5);
float3 c=lerp(float3(.088,.036,.018),float3(.225,.105,.056),smoothstep(.0,.95,rub));  // lighter than it looks: only blue light falls on it
c*=lerp(.72,1.18,smoothstep(.3,.7,age));
return c*(1.-.86*dent);""", pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return saturate(lerp(.66,.44,worn)+.28*(fine-.5)+.22*dent);', pins, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + 'return .42*(1.-.7*dent);', pins, scalar=True), 'MP_SPECULAR')
    # Grain, finer than the mesh
    out(custom(m, code + """
float3 g=0;
for(int i=0;i<2;i++){ float3 a=p*(i?17.:7.); float e=.3, at=f.n(a);
  g+=(float3(f.n(a+float3(e,0,0)),f.n(a+float3(0,e,0)),f.n(a+float3(0,0,e)))-at)/e*(i?.10:.13); }
g-=N*dot(g,N);
return normalize(N-g*(1.-.5*worn));""", dict(pins, N=node(m, 'VertexNormalWS'))), 'MP_NORMAL')
    return finish(m)


def veil(title, size, shape, thick, cover, steps=40, more=(), first=''):
    """Glowing mist or fire in a box of this size (cm). shape: HLSL that sets k, how dense it is at q (cm from the middle of the box), and c, its colour.
    thick: cm of k=1 after which one hardly sees through; cover: how much of what lies behind it hides. The lens may stand inside.
    more: what else of clock() the shape reads. first: HLSL that is done once for every pixel, before the way through the box (o: the lens from the middle of the box, d: where it looks)."""
    m = b.new_material(title, unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ALPHA_COMPOSITE)
    m.set_editor_property('disable_depth_test', True)  # solid things are met on the way, see SD
    m.set_editor_property('use_translucency_vertex_fog', False)
    n = custom(m, NOISE + """
if(S>0.) return float4(0,0,0,0);  // only the far walls of the box carry the picture
float3 box=float3(%f,%f,%f)*.5, d=normalize(W-C);
d+=step(abs(d),1e-4)*2e-4;
float3 o=C-O, a=(-box-o)/d, b=(box-o)/d, lo=min(a,b), hi=max(a,b);
float t0=max(0.,max(lo.x,max(lo.y,lo.z))), t1=min(hi.x,min(hi.y,hi.z));
t1=min(t1,length(W-C)*SD/max(PD,1.));
float dt=max(0.,t1-t0)/%d., see=1.; float3 sum=0;
%s
float j=frac(52.9829189*frac(dot(Parameters.SvPosition.xy,float2(.06711056,.00583715)))+.61803399*(ResolvedView.StateFrameIndex%%64u));
for(int i=0;i<%d;i++){
  float3 q=o+d*(t0+(i+j)*dt), c=0; float k=0;
  %s
  k*=saturate((t0+(i+j)*dt-20.)/160.);  // none right before the lens, where one would see how coarse it is
  float left=exp(-max(k,0.)*dt/%f);
  sum+=see*(1.-left)*c; see*=left;
}
return float4(sum,(1.-see)*%f);""" % (tuple(size) + (steps, first, steps, shape, thick, cover)),
               {'W': node(m, 'WorldPosition'), 'C': node(m, 'CameraPositionWS'), 'O': node(m, 'ObjectPositionWS'), 'S': node(m, 'TwoSidedSign'),
                'SD': node(m, 'SceneDepth'), 'PD': node(m, 'PixelDepth'), 'T': node(m, 'Time'), 'Lit': now(m, 'Lit'), **{name: now(m, name) for name in more}})
    n.set_editor_property('output_type', ue.CustomMaterialOutputType.CMOT_FLOAT4)
    for pin, on in (('MP_EMISSIVE_COLOR', dict(r=True, g=True, b=True, a=False)), ('MP_OPACITY', dict(r=False, g=False, b=False, a=True))):
        part = node(m, 'ComponentMask', **on)
        if not b.mel.connect_material_expressions(n, '', part, ''):
            raise RuntimeError('cannot connect the mask of ' + title)
        out(part, pin)
    return finish(m)


# Blue flames that stand on the water round the animal; where they stand and how high follows slow noise
MEET = (1150., 40.)  # where it stands when they meet
SPIRIT_FIRE, SPIRIT_THICK = (1480., 1480., 230.), 95.
FIRE_AT = (MEET[0] - 60, MEET[1], SPIRIT_FIRE[2] / 2 - 4)
SPIRIT = """
float z=q.z/box.z*.5+.5, r=length(q.xy);
float ring=smoothstep(170.,330.,r)*smoothstep(735.,430.,r);
float spot=smoothstep(-.10,.45,f.n(float3(q.xy/110.,T*.22))-.40);
float high=ring*spot*(.22+.95*f.n(float3(q.xy/38.,T*.9+9.)))*Lit;
float n=f.fbm(float3(q.xy/24.,q.z/64.-T*1.9));
k=saturate((high-z)*2.4+(n-.52)*5.2)*smoothstep(0.,.10,high)*smoothstep(1.,.70,z);
c=lerp(float3(.005,.075,.115),float3(.075,.32,.39),saturate(k*1.3-.25));
"""


def glow_function():
    """Light function: lamps that burn as the antlers do."""
    m = b.new_material('M_LitGlow')
    m.set_editor_property('material_domain', ue.MaterialDomain.MD_LIGHT_FUNCTION)
    out(custom(m, 'return (Lit*(.86+.08*sin(T*7.1+sin(T*3.7)*2.)+.06*sin(T*17.+sin(T*7.)*3.))).xxx;', {'T': node(m, 'Time'), 'Lit': now(m, 'Lit')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def cloak():
    return cloth('M_VisitorCloak', (.062, .027, .024), .88, True)


def common_materials():
    """What all levels of the film share."""
    kept = {k: ue.load_asset(SLICE_MATS + v) for k, v in dict(Fern='M_Fern', Grass='M_Grass', rock_moss_set_01='MI_rock_moss_set_01').items()}
    if None in kept.values():
        raise RuntimeError('missing materials: %s' % [k for k, v in kept.items() if not v])
    return dict(kept, Mud=ground(), Cloak=cloak(), Legs=cloth('M_VisitorLegs', (.050, .042, .034), .6), LitGlow=glow_function())


def build_materials():
    return dict(common_materials(), Hide=hide(), Coat=coat(), Antler=antler(), Halo=halo(), Sky=sky(), Water=water(), Tooth=tooth(),
                Fire=veil('M_SpiritFire', SPIRIT_FIRE, SPIRIT, SPIRIT_THICK, .15))


# ---------------------------------------------------------------- the place
# The shots in which it walks: a point it passes, a point it heads for, and the second of the shot at which it passes the first
ROUTES = dict(Marsh=((5500., 205.), (0., 110.), cue.length('Marsh')), Walk=((2550., 560.), (1500., 260.), 0.), Over=((1000., 70.), (-400., 20.), cue.length('Over')))


def walked(shot, seconds):
    """Where the walking animal is so many seconds into a shot, and its yaw."""
    (x0, y0), (x1, y1), when = ROUTES[shot]
    d = t.speed() * (seconds - when) / math.hypot(x1 - x0, y1 - y0)
    return x0 + (x1 - x0) * d, y0 + (y1 - y0) * d, (math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90) % 360


CLEAR = [(-600, 40, 300), (-110, 95, 200), (420, -760, 330), (430, -70, 330), MEET + (560,), (500, -540, 330), (600, -300, 250)]


def open_ground(x, y):
    if any(math.hypot(x - p[0], y - p[1]) < p[2] for p in CLEAR):
        return False
    for shot in ROUTES:
        (x0, y0, _), (x1, y1, _) = walked(shot, -.6), walked(shot, cue.length(shot) + .6)
        u = max(0., min(1., ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)))
        if math.hypot(x - x0 - (x1 - x0) * u, y - y0 - (y1 - y0) * u) < 230:
            return False
    return not (-700 < x < 1300 and abs(y) < 90 + .10 * (x + 700))  # the first lens looks through here


def build_marsh():
    for name in ('SM_MarshFar', 'SM_MarshNear'):
        a = b.register(actors.spawn_actor_from_class(ue.StaticMeshActor, V()), name, 'Ground')
        a.static_mesh_component.set_static_mesh(s.G[name])
        a.static_mesh_component.set_material(0, s.M['Mud'])
    b.put('Plane', 'Water', 'Water', (4000, 0, 0), (40000, 40000, 100), label='MarshWater', shadow=False)  # ends before the mist does
    c = b.put('Sphere', 'Sky', 'Mist', (1000, 0, 0), (80000, 80000, 80000), label='MistCeiling', shadow=False).static_mesh_component
    c.set_editor_property('affect_dynamic_indirect_lighting', False)
    c.set_editor_property('affect_distance_field_lighting', False)
    c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    # The roof itself is lost in the mist; only its teeth come down out of it
    groups = [(R(2600, 7600), R(-38, 38)) for _ in range(17)]  # they hang in groups, and there is empty roof between
    for _ in range(50):
        d, a = rng.choice(groups)
        d, a = d + rng.gauss(0, 260), math.radians(a + rng.gauss(0, 2.6))
        x, y = -640 + d * math.cos(a), d * math.sin(a)
        root, end = 900 + 1.05 * d, d * R(.24, .46)  # no lens of the film looks high enough to see where they are cut off
        name = rng.choice(('SM_ToothA', 'SM_ToothB', 'SM_ToothC'))
        k = (root - end) / s.G[name].get_bounding_box().max.z
        a = s.place(s.G[name], 'Tooth', 'Roof', x, y, root, rot(180 + R(-2, 2), R(-2, 2), R(0, 360)), k, 'Tooth')
        a.set_actor_scale3d(V(k * .62, k * .62, k))
        a.static_mesh_component.set_editor_property('disallow_nanite', True)  # it cannot draw see-through materials


def build_plants():
    """Dark clumps on the banks, as they stand all over the marsh of the original."""
    heads = []
    while len(heads) < 290:
        x, y = -500 + 8200 * rng.random() ** 1.3, 0
        y = R(-1, 1) * (700 + .62 * (x + 640))
        if mm.bed(x, y, False) > 2 and open_ground(x, y):
            heads.append((x, y, R(.7, 1.5) * (1.35 if rng.random() < .3 else 1.)))
    ferns, blades, stones = ({m: [] for m in s.S[k]} for k in ('fern_02', 'grass_bermuda_01', 'rock_moss_set_01'))
    blades = {m: [] for m in blades if not any(k in m.get_name() for k in ('dead', 'seedling', 'single'))}
    for x, y, k in heads:
        for _ in range(rng.randint(3, 8)):
            px, py = x + rng.gauss(0, 55 * k), y + rng.gauss(0, 55 * k)
            if open_ground(px, py):
                m = rng.choice(list(ferns))
                ferns[m].append(s.transform(m, px, py, mm.bed(px, py) - 3, rot(R(-14, 14), R(-14, 14), R(0, 360)), R(.8, 1.7) * k))
        for _ in range(70):
            px, py = x + rng.gauss(0, 95 * k), y + rng.gauss(0, 95 * k)
            if mm.bed(px, py) > 1.5 and open_ground(px, py):
                m = rng.choice(list(blades))
                blades[m].append(s.transform(m, px, py, mm.bed(px, py) - 1.5, rot(R(-16, 16), R(-16, 16), R(0, 360)), R(2.2, 5.)))
        if rng.random() < .4:
            m, size = rng.choice(list(stones)), R(.15, .38) * min(k, 1.3)  # the clumps are plants, a stone only peeps out of them
            stones[m].append(s.transform(m, x, y, mm.bed(x, y) - 40 * size, rot(R(-20, 20), R(-20, 20), R(0, 360)), size))
    for _ in range(26000):  # thin grass between them, near the lens
        px, py = R(-700, 3300), R(-1700, 1700)
        if mm.bed(px, py) > 4.5 and s.g.noise(px / 150., py / 150., 33) > .10 and math.hypot(px + 640, py) > 90:
            m = rng.choice(list(blades))
            blades[m].append(s.transform(m, px, py, mm.bed(px, py) - 1.5, rot(R(-16, 16), R(-16, 16), R(0, 360)), R(1.3, 2.8)))
    for kind, mat in ((ferns, 'Fern'), (blades, 'Grass'), (stones, 'rock_moss_set_01')):
        for mesh, rows in kind.items():
            if rows:
                s.scatter(mesh, mat, 'Plants', rows)


def build_fire():
    """The blue fire round the place where it calls. Dark until Lit rises."""
    x, y, _ = FIRE_AT
    a = b.put('Cube', 'Fire', 'Fire', FIRE_AT, SPIRIT_FIRE, label='SpiritFire', shadow=False)
    a.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    for k in range(4):
        at = math.pi * (k / 2. + .25)
        lamp('SpiritLight', 'Fire', (x + 430 * math.cos(at), y + 430 * math.sin(at), 85), 60., GLOW, 1700, 60, 'LitGlow', 0.)


def lamp(name, folder, at, candelas, color, reach, size, function=None, shine=.3):
    g = b.register(actors.spawn_actor_from_class(ue.PointLight, V(*at)), name, folder)
    p = g.point_light_component
    p.set_mobility(ue.ComponentMobility.MOVABLE)
    p.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    p.set_intensity(candelas)
    p.set_light_color(ue.LinearColor(*color, 1))
    p.set_attenuation_radius(reach)
    p.set_source_radius(size)
    p.set_editor_property('specular_scale', shine)
    if function:
        p.set_light_function_material(s.M[function])
    return g


def build_light():
    b.build_light()
    named = {a.get_actor_label(): a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG)}
    key = named['CeilingGlow']
    key.set_actor_rotation(rot(0, -30, 164), False)  # from behind the animal: it stands against the light
    c = key.get_component_by_class(ue.DirectionalLightComponent)
    c.set_intensity(1.5)
    c.set_light_color(ue.LinearColor(.42, .95, .90, 1))
    c.set_editor_property('light_source_angle', 8.)
    c.set_editor_property('specular_scale', 0.)  # against the light every wet leaf and every ripple has a white dot, and a thousand of them look like noise
    named['StarAmbient'].set_actor_location(V(0, 0, 500), False, False)
    named['StarAmbient'].light_component.set_intensity(6.5)
    q = named['Grade'].get_editor_property('settings')
    for k, v in dict(color_saturation=ue.Vector4(1.05, 1.05, 1.05, 1), color_contrast=ue.Vector4(1.12, 1.12, 1.12, 1), auto_exposure_bias=1.4, bloom_intensity=1.).items():
        q.set_editor_property('override_' + k, True)
        q.set_editor_property(k, v)
    named['Grade'].set_editor_property('settings', q)
    c = named['CaveMist'].component
    c.set_volumetric_fog(False)  # the air has one even colour here; what the antlers light up is the halo's work
    c.set_fog_density(.36)  # enough to lay a veil on the animal from ten metres off, as in the original
    c.set_fog_height_falloff(1.1)
    c.set_fog_max_opacity(1.)
    c.set_editor_property('fog_cutoff_distance', 36000.)  # the bright band behind it all is painted on the ceiling; every corner of ground and water is nearer
    c.set_editor_property('fog_inscattering_luminance', ue.LinearColor(*MIST, 1))


# ---------------------------------------------------------------- the animal
def ancestor(mesh, name, at, yaw):
    """(the animal, what hangs from its head)"""
    t.HIDE = s.M['Hide']
    a = t.stag(mesh, name, at, yaw)
    c = a.skeletal_mesh_component
    slots = [str(k) for k in c.get_material_slot_names()]
    for part in ('Coat', 'Antler'):
        c.set_material(slots.index(part), s.M[part])
    turn = math.radians(yaw)

    def place(x, y, z):  # from the rig's axes (x to its left, y to its tail) to the level
        x, y = x * TALL, -y * TALL
        return at[0] + x * math.cos(turn) - y * math.sin(turn), at[1] + x * math.sin(turn) + y * math.cos(turn), at[2] + z * TALL
    more = []
    for tag, x, y, z in (('L', 60, -50, 206), ('R', -54, -50, 202)):
        more.append(lamp('%s_Glow%s' % (name, tag), 'Stag', place(x, y, z), 18., GLOW, 1900, 42))
    x, y, z = place(5, -50, 198)
    h = b.put('Sphere', 'Halo', 'Stag', (x, y, z), (HALO, HALO, HALO), label=name + '_Halo', shadow=False)
    h.static_mesh_component.set_mobility(ue.ComponentMobility.MOVABLE)
    h.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    more.append(h)
    rule = ue.AttachmentRule.KEEP_WORLD
    for g in more:
        if not g.attach_to_component(c, 'Head', rule, rule, rule, False):
            raise RuntimeError('cannot hang %s on the head' % g.get_actor_label())
    return a, more


def only_between(q, actor, lo, hi, who=None):
    seen = t.section((who or q.add_possessable(actor)).add_track(ue.MovieSceneVisibilityTrack), 0, t.END).get_all_channels()[0]
    for f, v in ([(0, False)] if lo else []) + [(lo, True)] + ([(hi, False)] if hi < t.END else []):
        seen.add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE)


def camera(q, cuts, name, focal, lo, hi, keys):
    """keys: (frame, eye, target)"""
    s.cam(name, keys[0][1], keys[0][2], focal)
    a = [x for x in actors.get_all_level_actors() if x.get_actor_label() == name][0]
    c = a.get_cine_camera_component()
    plate = c.get_editor_property('filmback')
    plate.set_editor_property('sensor_width', 36.)
    plate.set_editor_property('sensor_height', 20.25)
    c.set_editor_property('filmback', plate)
    who = q.add_possessable(a)
    move = t.section(who.add_track(ue.MovieScene3DTransformTrack), lo, hi).get_all_channels()
    for f, eye, to in keys:
        r = ue.MathLibrary.find_look_at_rotation(V(*eye), V(*to))
        for j, v in enumerate(tuple(eye) + (r.roll, r.pitch, r.yaw)):
            move[j].add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE, ue.MovieSceneKeyInterpolation.LINEAR)
    t.section(cuts, lo, hi).set_camera_binding_id(q.get_binding_id(who))


def visitor(q, shot, lo, hi, floor, at=None, reaching=False):
    """The visitor in one shot, walking as ancestor_cue.py says or standing at a point. How legs and cloak move is in the clip of that shot
    (visitor_rig.py); it was made for exactly this pace, so the feet stay where they are put. reaching: the figure with one arm held out (reach_rig.py)."""
    (x0, y0), (x1, y1) = (at, at) if at else cue.VISITOR[shot][:2]
    way = math.hypot(x1 - x0, y1 - y0)
    yaw = (math.degrees(math.atan2(y1 - y0, x1 - x0)) if way else 0.) - 90.
    mesh, clips = i.rig(i.SOURCE + '../Visitor/SK_Visitor%s.glb' % ('Reach' if reaching else ''), i.HOME + '/Visitor' + ('Reach' if reaching else ''), 1.)
    g = b.register(actors.spawn_actor_from_class(ue.SkeletalMeshActor, V(x0, y0, floor(x0, y0)), rot(0, 0, yaw)), 'Visitor' + shot, 'Visitor')
    c = g.skeletal_mesh_component
    c.set_skinned_asset_and_update(mesh)
    c.set_collision_profile_name('NoCollision')  # they stay in the level, unseen, while one walks there
    slots = [str(k) for k in c.get_material_slot_names()]
    for part in ('Cloak', 'Legs') + (('Glove',) if reaching else ()):
        c.set_material(slots.index(part), s.M[part])
    c.set_editor_property('bounds_scale', 1.6)
    c.set_editor_property('visibility_based_anim_tick_option', ue.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    who = q.add_possessable(g)
    only_between(q, g, lo, hi, who)
    part = t.section(who.add_track(ue.MovieSceneSkeletalAnimationTrack), lo, hi)
    p = part.get_editor_property('params')
    name = shot if way else 'Reach' if reaching else 'Stand'
    p.set_editor_property('animation', next(a for n, a in clips.items() if n == name or n.endswith('_' + name) or len(clips) == 1))
    part.set_editor_property('params', p)
    move = t.section(who.add_track(ue.MovieScene3DTransformTrack), lo, hi).get_all_channels()
    for f in range(lo, hi + 1):
        u = cue.walked(shot, (f - lo) / FPS)[0] / way if way else 0.
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        ground_ = sum(floor(x + d, y) for d in (-30, 0, 30)) / 3.
        for j, v in enumerate((x, y, ground_ - 1, 0., 0., yaw)):
            move[j].add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE, ue.MovieSceneKeyInterpolation.LINEAR)
    return g


def low(x, y):
    """Where a hoof finds hold: the bottom of the sheet, not the water."""
    return max(mm.bed(x + dx, y + dy, False) for dx in (-110, 0, 110) for dy in (-45, 0, 45))


def glide(lo, hi, first, last, ease=.6, shake=None):
    """Keys for camera(): from (eye, target) to (eye, target); ease 0 moves evenly, 1 starts and ends at rest. shake: cm up or down at a second."""
    keys = []
    for f in sorted(set(range(lo, hi, 1 if shake else 4)) | {hi}):
        u = (f - lo) / (hi - lo)
        u += ease * (u * u * (3 - 2 * u) - u)
        eye, to = (tuple(p + (q - p) * u for p, q in zip(one, two)) for one, two in zip(first, last))
        if shake:
            jolt = shake((f - lo) / FPS)
            eye, to = eye[:2] + (eye[2] + jolt,), to[:2] + (to[2] - jolt,)
        keys.append((f, eye, to))
    return keys


def open_film(film, lit):
    """(sequence, its track of cuts). lit: how bright the light burns at a second of this film."""
    path = i.HOME + '/LS_' + film
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    q = b.tools.create_asset('LS_' + film, i.HOME, ue.LevelSequence, ue.LevelSequenceFactoryNew())
    q.set_display_rate(ue.FrameRate(FPS, 1))
    q.set_playback_start(0)
    q.set_playback_end(t.END)
    ticking = q.add_track(ue.MovieSceneMaterialParameterCollectionTrack)
    ticking.set_editor_property('mpc', clock())
    part = t.section(ticking, 0, t.END)
    ticks = q.get_tick_resolution()
    for f in range(t.END + 1):
        at = ue.FrameNumber(f * (ticks.numerator // ticks.denominator // FPS))
        part.add_scalar_parameter_key('Now', at, f / FPS)
        part.add_scalar_parameter_key('Lit', at, lit(f / FPS))
    return q, q.add_track(ue.MovieSceneCameraCutTrack)


def build_sequence(mesh, clips):
    def clip(name):
        return next(a for n, a in clips.items() if n == name or n.endswith('_' + name))
    begin = cue.start('Marsh')
    q, cuts = open_film('Ancestor', lambda sec: cue.lit(begin + sec))

    def bring(name, at, yaw, what, lo, hi, path=None, skip=0.):
        a, more = ancestor(mesh, name, at, yaw)
        t.play(q, a, clip(what), lo, hi, path, skip)
        for g in more:
            only_between(q, g, lo, hi)

    def walks(name, shot):
        lo, hi = CUTS[shot]
        steps = []
        for f in range(0, hi - lo + 1, 5):
            px, py, yaw = walked(shot, f / FPS)
            steps.append((lo + f, px, py, low(px, py), yaw))
        steps = [r[:3] + (sum(o[3] for o in steps[max(0, n - 6):n + 7]) / len(steps[max(0, n - 6):n + 7]), r[4]) for n, r in enumerate(steps)]
        bring(name, steps[0][1:4], steps[0][4], 'Walk', lo, hi, steps)
        ue.log('SIOFRA %s: from %s to %s' % (shot, steps[0], steps[-1]))
        return steps

    def bank(x, y):
        return max(mm.bed(x, y), 0.)
    x, y = MEET
    here = (x, y, low(x, y))

    # Nobody, a bright line of mist, and then antlers in it
    lo, hi = CUTS['Marsh']
    visitor(q, 'Marsh', lo, hi, bank)
    walks('AncestorNears', 'Marsh')
    camera(q, cuts, 'Cine_Marsh', 35., lo, hi, glide(lo, hi, ((-580., 30., 160.), (1250., 122., 235.)), ((-480., 34., 164.), (1250., 122., 245.))))

    # It comes through the water
    lo, hi = CUTS['Walk']
    steps = walks('AncestorWalks', 'Walk')
    eye = (420., -760., 112.)
    camera(q, cuts, 'Cine_Walk', 37., lo, hi, [(f, eye, (px - 70, py - 16, 292.)) for f, px, py, _, _ in steps])

    # And is above the lens
    lo, hi = CUTS['Over']
    falls = [(sec - lo / FPS, power) for sec, _, _, power in hoofprints('Over') if power == 1.]
    walks('AncestorOver', 'Over')

    def heavy(sec):
        near = .35 + .65 * min(1., max(0., sec / cue.length('Over')))
        return sum(-2.6 * near * math.exp(-8. * (sec - at)) * math.sin(34. * (sec - at)) for at, _ in falls if at < sec)
    camera(q, cuts, 'Cine_Over', 24., lo, hi, glide(lo, hi, ((430., -70., 62.), (1500., 60., 250.)), ((430., -70., 62.), (900., 60., 330.)), 1., heavy))

    # They face each other, as in the picture of the original
    lo, hi = CUTS['Face']
    visitor(q, 'Face', lo, hi, bank, mm.STAND[:2])
    bring('AncestorFaces', here, 91., 'LowBreathe', lo, hi)
    camera(q, cuts, 'Cine_Face', 38., lo, hi, glide(lo, hi, ((-610., -30., 170.), (1150., 88., 282.)), ((-470., -34., 168.), (1150., 78., 296.))))

    # It calls; the camera is close to the water first, then at its head, then before it
    lo, hi = CUTS['Call'][0], CUTS['Gaze'][1]
    bring('AncestorCalls', here, 91., 'Lift', lo, hi, skip=cue.LIFT * i.RATE)
    lo, hi = CUTS['Call']
    camera(q, cuts, 'Cine_Call', 24., lo, hi, glide(lo, hi, ((430., -560., 58.), (1080., 40., 285.)), ((500., -500., 58.), (1080., 40., 325.))))
    lo, hi = CUTS['Cry']
    camera(q, cuts, 'Cine_Cry', 30., lo, hi, glide(lo, hi, ((560., -300., 235.), (1050., 45., 440.)), ((610., -330., 225.), (1050., 45., 450.)), .3))
    lo, hi = CUTS['Gaze']
    camera(q, cuts, 'Cine_Gaze', 28., lo, hi, glide(lo, hi, ((330., 10., 118.), (1000., 44., 335.)), ((420., 14., 128.), (1000., 44., 318.)), .5))
    assets.save_loaded_asset(q, False)


def film(level, make):
    """Opens a level of its own, lets make() fill it, and saves it if it is still the one that is open."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    b.MAP = '/Game/Maps/L_Siofra' + level

    def only_here():
        name = world.get_editor_world().get_path_name()
        if not name.startswith(b.MAP + '.'):
            raise RuntimeError('the open level is %s, nothing saved' % name)
    t.END = max(hi for _, hi in cue.frames(level).values())
    b.open_level()
    only_here()
    make()
    t.build_preset(level, 8, (2560, 1440))
    t.build_preset(level, 1, (960, 540), name=level + 'Draft')
    for n, (lo, hi) in enumerate(cue.frames(level).values()):  # three frames out of the middle of every shot, as good as the film itself
        t.build_preset(level, 8, (2560, 1440), ((lo + hi) // 2, 3), level + 'Test%d' % n)
    only_here()
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + b.MAP)
    ue.log('SIOFRA %s saved, actors: %d, level %s' % (level, len(actors.get_all_level_actors()), world.get_editor_world().get_path_name()))


def marsh():
    s.G = s.import_generated()
    s.S = s.load_scans()
    b.M = s.M = build_materials()
    mesh, clips = i.rig()
    for step in (build_marsh, build_plants, build_fire, build_light):
        step()
        ue.log('SIOFRA step done: ' + step.__name__)
    build_sequence(mesh, clips)


def main():
    film('Ancestor', marsh)
    ue.log('SIOFRA ancestor saved')


if __name__ == '__main__':
    main()
