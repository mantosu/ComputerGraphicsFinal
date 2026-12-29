"""Build L_AldrethWakes and LS_AldrethWakes: the round lake once more, and the entrance of Aldreth staged like the one of Dragonlord Placidusax.

Run inside Unreal Editor 5.6. Times come from aldreth_cue.py, lenses from views.py, bones and motion from twin_rig.py (SourceAssets/cine),
falling columns and rocks from events.py, the place from build_dragon.py. Everything that changes is driven by the sequence, partly through one
material parameter collection, so any frame can be rendered on its own.
"""
import glob
import hashlib
import math
import os
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import aldreth_cue as cue  # noqa: E402
import build_dragon as d  # noqa: E402
import events  # noqa: E402
import ruin_mesh as rm  # noqa: E402
import views  # noqa: E402

b, s = d.b, d.s
b.TAG = 'siofra_cine'
b.MAP = '/Game/Maps/L_AldrethWakes'
b.MATS = '/Game/Cine/Materials'
HOME = '/Game/Cine'
SOURCE = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets/cine/'
assets, actors, mel, node, custom, out, finish, V, R, rot = d.assets, d.actors, b.mel, d.node, d.custom, d.out, d.finish, d.V, d.R, d.rot
FPS, FRAMES = cue.FPS, int(cue.END * cue.FPS)
CM = views.TALL * 100.  # one drake unit on the stage
CLOCK = {'Now': lambda t: t, 'Back': lambda t: events.back(t) if t < cue.start('Above') else -100., 'Fold': lambda t: cue.trunk('low', t) * CM,
         'Ahead': lambda t: cue.trunk('ahead', t) * CM, 'Heave': lambda t: cue.at(cue.HEAVE, t), 'Flash': cue.flash}
DELAYED = ('Now', 'Back', 'Fold', 'Ahead', 'Heave')  # these move things, so the renderer also needs last frame's value for its motion vectors
NAMES = ['Lift', 'EyeA', 'EyeB', 'Bright', 'Mist'] + sorted(CLOCK) + [k + 'Was' for k in DELAYED]


def value(name, t):
    if name.endswith('Was'):
        return CLOCK[name[:-3]](max(0., t - 1. / FPS))
    return CLOCK[name](t) if name in CLOCK else cue.at(cue.TRACKS[name], t)


# ---------------------------------------------------------------- clock
def collection():
    path = HOME + '/MPC_Aldreth'
    c = ue.load_asset(path) if assets.does_asset_exist(path) else b.tools.create_asset('MPC_Aldreth', HOME, ue.MaterialParameterCollection, ue.MaterialParameterCollectionFactoryNew())
    if sorted(str(n) for n in c.get_scalar_parameter_names()) != sorted(NAMES):
        rows = []
        for n in NAMES:
            p = ue.CollectionScalarParameter()
            p.set_editor_property('parameter_name', n)
            p.set_editor_property('default_value', value(n, 0.))
            rows.append(p)
        c.set_editor_property('scalar_parameters', rows)
        assets.save_loaded_asset(c, False)
    return c


def wire(a, z, pin=''):
    if not mel.connect_material_expressions(a, '', z, pin):
        raise RuntimeError('cannot connect %s to %s' % (a.get_name(), z.get_name()))
    return z


def cues(m, *names, **renamed):
    """Nodes that read the clock."""
    res = {}
    for pin, name in list(zip(names, names)) + list(renamed.items()):
        n = node(m, 'CollectionParameter', collection=MPC)
        n.set_editor_property('parameter_name', name)
        if name in DELAYED:
            was = node(m, 'CollectionParameter', collection=MPC)
            was.set_editor_property('parameter_name', name + 'Was')
            both = node(m, 'PreviousFrameSwitch')
            wire(n, both, 'Current Frame')
            wire(was, both, 'Previous Frame')
            n = both
        res[pin] = n
    return res


def home(m):
    """Where an instance was put."""
    n = node(m, 'TransformPosition')
    n.set_editor_property('transform_source_type', ue.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE)
    n.set_editor_property('transform_type', ue.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    return wire(node(m, 'Constant3Vector', constant=ue.LinearColor(0, 0, 0, 1)), n)


def given(m, *names):
    """Numbers that every instance brings along, in this order."""
    return {k: node(m, 'PerInstanceCustomData', data_index=i, const_default_value=0.) for i, k in enumerate(names)}


# ---------------------------------------------------------------- the animal's materials
def rest_of(m):
    """Place and normal on the resting mesh, so that a pattern is carried along by a moving body."""
    return (wire(custom(m, 'return X*%f;' % views.TALL, {'X': node(m, 'PreSkinnedPosition')}), node(m, 'VertexInterpolator')),
            wire(node(m, 'PreSkinnedNormal'), node(m, 'VertexInterpolator')))


def scar_of(m):
    n = node(m, 'TextureCoordinate')
    n.set_editor_property('coordinate_index', 1)
    return n


def live_hide():
    """Old stone hide. Its pattern is laid out on the resting mesh and carried along, scars are pale and smooth, the last of the tail is night sky."""
    m = b.new_material('M_LiveHide', two_sided=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('tangent_space_normal', False)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_OPAQUE)
    rest, flat = rest_of(m)
    world, n = node(m, 'WorldPosition'), node(m, 'VertexNormalWS')
    k = d.scalars(m, Grain=0., Gain=.46, Night=0., Wound=0.)
    look = {}
    for tag, name, metres in (('A', 'marble_rock_01', 9.), ('B', 'mossy_rock', 3.1)):
        for axis, uv in (('X', 'P.yz'), ('Y', 'P.xz'), ('Z', 'P.xy')):
            at = s.custom2(m, 'return %s/%f;' % (uv, metres * 100), {'P': rest})
            look['D' + tag + axis] = s.sample(m, s.tex(name + '_Diffuse'), at)
            look['N' + tag + axis] = s.sample(m, s.tex(name + '_nor_dx'), at, 'NORMAL')
    big = s.sample(m, s.tex('brown_mud_Displacement'), s.custom2(m, 'return (P.xy+P.z*float2(.7,.53))/2300.;', {'P': rest}), 'MASKS')
    skin = s.sample(m, d.drake_normal(), node(m, 'TextureCoordinate'), 'NORMAL')
    settled = d.NOISE + """
float have=2.2-Night*saturate((-P.x-5000.)/1700.)*2.1;
float q=f.fbm(P/760.)*.8+f.fbm(P/150.)*.25;
float stone=smoothstep(-.012,.012,have-q);
"""
    out(custom(m, settled + """
float3 w=pow(abs(N),5.); w/=dot(w,1.);
float3 L=float3(.3,.59,.11);
float a=dot(DAX.rgb*w.x+DAY.rgb*w.y+DAZ.rgb*w.z,L), c=dot(DBX.rgb*w.x+DBY.rgb*w.y+DBZ.rgb*w.z,L);
float wet=saturate(1.-(W.z-20.-(G.r-.4)*240.)/160.);
float3 col=lerp(a,c,.45)*float3(.74,.85,1.)*lerp(.55,1.1,G.r)*Gain*(1.-.55*Grain*saturate((1.-S.z)*2.2));
float old=smoothstep(.08,.75,M.x+(f.fbm(P/45.)-.5)*.35*saturate(M.x*4.));
col=lerp(col,lerp(float3(.155,.150,.170)*(.7+.9*c),float3(.050,.016,.020)*(.5+1.5*a),Wound),old*.85);
return col*lerp(1.,.45,wet)*stone;""", dict({'P': rest, 'N': flat, 'W': world, 'G': big, 'S': skin, 'M': scar_of(m)}, Gain=k['Gain'], Grain=k['Grain'], Night=k['Night'], Wound=k['Wound'],
                                           **{a: c for a, c in look.items() if a[0] == 'D'})), 'MP_BASE_COLOR')
    out(custom(m, """
float wet=saturate(1.-(W.z-20.-(G.r-.4)*240.)/160.);
float run=smoothstep(.5,3.,Now-%.2f)*(1.-smoothstep(20.,40.,Now-%.2f));  // it has just come out of the water
return lerp(lerp(lerp(.74,.55,saturate(M.x)),.34,run*(.35+.65*G.r)),.24,wet);""" % (cue.RISE, cue.RISE), dict({'W': world, 'G': big, 'M': scar_of(m)}, **cues(m, 'Now')), scalar=True), 'MP_ROUGHNESS')
    slopes = {}
    for pin, src in (('X', rest), ('Z', node(m, 'WorldPosition', world_position_shader_offset=ue.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE))):
        for kind in ('DDX', 'DDY'):
            slopes[pin + kind[2]] = wire(src, node(m, kind))
    out(custom(m, """
float3 r=normalize(F);
float3 w=pow(abs(r),5.); w/=dot(w,1.);
float2 x=(NAX.xy+NBX.xy*.8)*w.x, y=(NAY.xy+NBY.xy*.8)*w.y, z=(NAZ.xy+NBZ.xy*.8)*w.z;
float3 rough=(float3(0,x.x,x.y)+float3(y.x,0,y.y)+float3(z.x,z.y,0))*lerp(.8,.5,Grain)*(1.-.55*saturate(M.x));
rough-=r*dot(rough,r);
// The bumps are known on the resting skin; the two pairs of screen slopes say how that patch has turned since
float vol=dot(r,cross(XX,XY));
float3 moved=0;
if(abs(vol)>1e-7) moved=(ZX*dot(rough,cross(XY,r))+ZY*dot(rough,cross(r,XX)))/vol;
moved*=min(1.,1.5*length(rough)/max(length(moved),1e-5));
float3 scale=mul(float3(S.xy*1.5,S.z),Parameters.TangentToWorld);
return normalize(normalize(lerp(N,scale,Grain))+moved);""",
               dict({'N': n, 'F': flat, 'S': skin, 'Grain': k['Grain'], 'M': scar_of(m)}, **slopes, **{a: c for a, c in look.items() if a[0] == 'N'})), 'MP_NORMAL')
    out(custom(m, settled + """
if(stone>.999) return float3(0,0,0);
float3 v=W/2100.-normalize(V)*4.2; v.x+=T*.05;
float cloud=smoothstep(.40,.78,f.fbm(v/1.9+f.fbm(v/1.1)*.8));
float3 col=float3(.004,.012,.034)+cloud*lerp(float3(.05,.055,.21),float3(.02,.12,.25),smoothstep(.35,.62,f.fbm(v/2.4+3.)))*.55;
for(int i=0;i<3;i++){
  float e=.30+i*.21;
  float3 c=floor(v/e), o=float3(f.h(c),f.h(c+17.),f.h(c+31.))*.6+.2;
  float r=length(frac(v/e)-o)*e;
  col+=step(.72,f.h(c+53.))*exp(-r*r*2600.)*float3(.7,.9,1.)*(1.+7.*pow(f.h(c+97.),5.));
}
float edge=pow(1.-saturate(abs(dot(normalize(N),normalize(V)))),5.);  // an outline, or it is lost against the night
return (1.-stone)*(col*.85+edge*float3(.018,.045,.105));""",
               dict({'P': rest, 'W': world, 'N': n, 'V': node(m, 'CameraVectorWS'), 'T': node(m, 'Time')}, Night=k['Night'])), 'MP_EMISSIVE_COLOR')
    return finish(m)


def live_eyes():
    m = b.new_material('M_LiveEyes', unlit=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    out(custom(m, d.NOISE + """
float close=1.-saturate((length(C-W)-1500.)/2500.);  // from afar a lamp, up close an eye: slit, iris and rim, none of it burnt out
float a=3.14159*U.x, b=6.28319*U.y;  // U.x runs along the eye, U.y around it
float along=cos(a), up=sin(a)*sin(b), off=acos(saturate(sin(a)*abs(cos(b))));  // off: radians from its middle
float slit=smoothstep(0.,.055,abs(along)-.085*sqrt(saturate(1.-up*up*2.4)));
float thread=f.fbm(float3(atan2(up,along)*9.,off*2.2,3.))*.9+f.fbm(float3(atan2(up,along)*31.,off*1.5,8.))*.6;
float3 iris=lerp(float3(.14,.52,.95),float3(.012,.075,.30),smoothstep(.10,.95,off))*(.35+1.25*thread);
iris*=slit*(1.-.93*smoothstep(.86,1.06,off));
return lerp(float3(2.2,6.,11.),iris,close)*lerp(A,B*(.8+.4*Bright),Which);""",
               dict(d.scalars(m, Which=0.), U=node(m, 'TextureCoordinate'), W=node(m, 'WorldPosition'), C=node(m, 'CameraPositionWS'), **cues(m, 'Bright', A='EyeA', B='EyeB'))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def web_material():
    """The skin between the fingers: thin, dark, veined, and light comes through it."""
    m = b.new_material('M_LiveWeb', two_sided=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    rest, _ = rest_of(m)
    veins = d.NOISE + """
float a=abs(f.fbm(P/330.)-.5), c=abs(f.fbm(P/120.+9.)-.5);
float vein=saturate(1.-a*26.)*.8+saturate(1.-c*20.)*.4;
float blot=f.fbm(P/520.+4.);
"""
    out(custom(m, veins + 'return float3(.052,.050,.056)*lerp(.35,1.6,blot)*(1.-.45*vein);', {'P': rest}), 'MP_BASE_COLOR')
    out(custom(m, veins + 'return float3(.092,.062,.082)*lerp(.25,1.6,blot)*(1.-.80*vein);', {'P': rest}), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.55), 'MP_ROUGHNESS')
    return finish(m)


def flesh_material(name, code, rough):
    """Mouth, teeth and bare bone: a colour worked out from the resting place."""
    m = b.new_material(name, two_sided=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    rest, _ = rest_of(m)
    out(custom(m, d.NOISE + code, {'P': rest, 'U': node(m, 'TextureCoordinate')}), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=rough), 'MP_ROUGHNESS')
    return finish(m)


# ---------------------------------------------------------------- the mirror, stone, light
TINT = (.78, .80, .84)  # what the mirror gives back when one looks straight down; towards the horizon it gives back everything. Any bluer and the night in it turns to ink, see mirror_check.py


def rings_code():
    """Slope of the water: a hair of current, and a ring for everything that ever struck it. Rings of the backward fall close in on where it was struck."""
    rows = events.rings()
    current = []
    for i, (crests, slope) in enumerate(((420., .0016), (290., .0015), (205., .0014), (150., .0012), (108., .0010), (79., .0008), (58., .0006), (43., .0004), (31., .0003))):
        turn = i * 2.39996 + .4  # no two the same way
        current.append('float4(%.4f,%.4f,%.1f,%.5f)' % (math.cos(turn), math.sin(turn), crests, slope))
    return """
static const float4 W[%d]={%s};  // the current: which way, cm from crest to crest, slope. Reckoned, not a picture of waves: a mirror shows every star once for each texel of that
static const float4 E[%d]={%s};  // x, y, second, strength; below zero: on the clock that runs backwards
float2 g=0;
for(int w=0;w<%d;w++){
  float2 to=W[w].xy; float grain=abs(dot(DX.xy,to))+abs(dot(DY.xy,to));
  g+=to*W[w].w*cos(6.2832*(dot(P.xy,to)-9.*T)/W[w].z+w*1.7)*saturate(1.6-4.*grain/W[w].z);
}
g*=1.+5.*Heave;
[loop] for(int i=0;i<%d;i++){
  float hard=abs(E[i].w), age=(E[i].w<0.?Back:Now)-E[i].z;
  if(age<=0.||age>4.+7.*hard) continue;
  float2 v=P.xy-E[i].xy; float r=max(length(v),1.);
  float lam=13.+150.*hard, x=r-(95.+430.*hard)*age, wide=lam*(1.2+1.1*age);  // cm: from crest to crest, behind the first one, how many follow it
  if(x>2.5*wide||x<-2.5*wide) continue;
  v/=r;
  float foot=abs(dot(DX.xy,v))+abs(dot(DY.xy,v));  // a ring finer than the picture would only glitter
  g+=v*cos(6.2832*x/lam)*exp(-x*x/(wide*wide))*(.05+.20*hard)*exp(-age/(.7+2.6*hard))*sqrt(lam/(lam+r*.35))*saturate(1.6-4.*foot/lam);
}
float3 n=normalize(float3(-g,1.));
""" % (len(current), ','.join(current), len(rows), ','.join('float4(%.0f,%.0f,%.3f,%.3f)' % (x, y, t, -hard if clock else hard) for t, x, y, hard, clock in rows), len(current), len(rows))


# The flame of build_slice.py marched once more along the reflected ray: Lumen leaves translucent things out of its mirrors
FLAME_CODE = """
struct F {
  float h(float3 p){ p=frac(p*.3183+.1); p*=17.; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float n(float3 p){
    float3 i=floor(p),f=frac(p); f=f*f*(3-2*f);
    return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
  }
  float fbm(float3 p){ return .5*n(p)+.27*n(p*2.1+3.)+.15*n(p*4.3+7.)+.08*n(p*8.7+1.); }
} f;
float3 v=normalize(V), d=reflect(-v,n);
float3 give=float3(%f,%f,%f); give+=(1.-give)*pow(1.-saturate(dot(n,v)),5.);
// The mirror reckons with the mist itself, but not with the light that lamps leave hanging in it
float3 haze=give*float3(.034,.036,.034)*(1.-exp(-Mist/(saturate(d.z)+.25)));
d+=step(abs(d),1e-4)*2e-4;
float3 o=P-float3(%f,%f,%f), box=float3(%f,%f,%f)*.5;
float3 a=(-sign(d)*box-o)/d, z1=(sign(d)*box-o)/d;
float near=max(a.x,max(a.y,a.z)), far=min(z1.x,min(z1.y,z1.z));
if(near<0.||far<=near) return haze;
float2 rim=o.xy+d.xy*((%f-P.z)/d.z);
if(length(rim)<80.) return haze;  // the bowl is in the way
float dt=(far-near)/24.; float3 sum=0;
[loop] for(int j=0;j<24;j++){
  float3 q=o+d*(near+(j+.5)*dt);
  float z=q.z/box.z*.5+.5;
  float2 s=float2(f.n(float3(z*2.6-T*1.3,T*.4,3.)),f.n(float3(z*2.6-T*1.1,T*.5,11.)))-.5;
  float2 u=q.xy/box.x-s*z*.75;
  float w=.62*smoothstep(-.05,.16,z)*pow(saturate(1.-z),.8);
  float m=f.fbm(float3(u*3.4,z*4.6-T*2.4));
  float k=saturate((w*(2.3*m-.12)-length(u))*4.2)*smoothstep(z*.62,z*.62+.22,m+.14);
  sum+=lerp(float3(1.,.13,.012),float3(1.,.46,.10),saturate(k*1.7-.25))*k*dt;
}
return sum*.045*give+haze;"""


def mirror():
    """The floor of the hall: still water a finger deep over something black, in which everything stands a second time."""
    m = b.new_material('M_Mirror')
    m.set_editor_property('tangent_space_normal', False)
    pos, clock = node(m, 'WorldPosition'), node(m, 'Time')
    near = node(m, 'WorldPosition', world_position_shader_offset=ue.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    pins = dict({'P': pos, 'T': clock, 'DX': wire(near, node(m, 'DDX')), 'DY': wire(near, node(m, 'DDY'))}, **cues(m, 'Now', 'Back', 'Heave'))
    # In the picture lamps turn thick mist grey. The mirror knows only its own blue, so some of the blue is taken out of what it gives back, and of the green, or it would be teal
    out(custom(m, 'return lerp(float3(%f,%f,%f),float3(.95,.72,.47),saturate((Mist-.06)/.3)*step(%f,Now));' % (TINT + (cue.start('Behind') - .02,)), cues(m, 'Mist', 'Now')), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=1.), 'MP_METALLIC')
    out(node(m, 'Constant', r=.012), 'MP_ROUGHNESS')
    out(custom(m, rings_code() + 'return n;', pins), 'MP_NORMAL')
    x, y, z = views.FIRE
    bowl = z - 14 + 318
    out(custom(m, rings_code() + FLAME_CODE % (TINT + (x, y, bowl + s.FLAME[1] / 2 - 8, s.FLAME[0], s.FLAME[0], s.FLAME[1], bowl + 34)), dict(pins, V=node(m, 'CameraVectorWS'), **cues(m, 'Mist'))), 'MP_EMISSIVE_COLOR')
    return finish(m)


AGE = 'float age=lerp(Now,Back,Clock)-Born;\n'  # one of the two clocks runs backwards, and with it everything that hangs on it


def splash_material():
    """Water thrown up by what falls into it. Each instance waits at the place of the blow."""
    m = b.new_material('M_Splash', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('max_world_position_offset_displacement', 3000.)
    k = node(m, 'PerInstanceRandom')
    out(custom(m, 'return float3(.075,.115,.195)*(.4+1.4*frac(K*7.3))+Flash*float3(.35,.5,.8);', dict({'K': k}, **cues(m, 'Flash'))), 'MP_EMISSIVE_COLOR')
    out(custom(m, AGE + """
float r1=frac(K*17.31), r2=frac(K*91.7), r3=frac(K*313.1);
float a=6.2832*r1;
float3 v=float3(float2(cos(a),sin(a))*lerp(40.,620.,r3)*(1.-.5*r2),lerp(420.,2050.,pow(r2,1.7)))*sqrt(Hard);
float3 p=v*age-float3(0,0,490.5*age*age), way=v-float3(0,0,981.*age);
float on=step(0.,age)*step(-20.,p.z);
way/=max(length(way),1.);
float3 q=W-O;
q+=way*dot(q,way)*1.8;
return on*(p+q)-(W-O);""", dict({'K': k, 'O': home(m), 'W': node(m, 'WorldPosition')}, **given(m, 'Born', 'Hard', 'Clock'), **cues(m, 'Now', 'Back'))), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def spray_material():
    """The mist that hangs over a blow for a while."""
    m = b.new_material('M_Spray', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('max_world_position_offset_displacement', 3000.)
    k = node(m, 'PerInstanceRandom')
    there = wire(custom(m, AGE + 'return step(0.,age)*smoothstep(0.,.25,age)*exp(-age*.75)*step(age,7.);', dict(given(m, 'Born', 'Hard', 'Clock'), **cues(m, 'Now', 'Back')), scalar=True), node(m, 'VertexInterpolator'))
    out(custom(m, 'return float3(.050,.080,.165)+Flash*float3(.25,.35,.6);', cues(m, 'Flash')), 'MP_EMISSIVE_COLOR')
    out(custom(m, d.NOISE + """
float face=pow(saturate(abs(dot(normalize(N),normalize(V)))),2.2);
return .34*There*face*smoothstep(.28,.72,f.fbm(P/310.+K*19.));""", {'There': there, 'K': k, 'N': node(m, 'VertexNormalWS'), 'V': node(m, 'CameraVectorWS'), 'P': node(m, 'WorldPosition')}, scalar=True), 'MP_OPACITY')
    out(custom(m, AGE + """
float r1=frac(K*17.31), r2=frac(K*91.7);
float on=step(0.,age), g=1.-exp(-1.7*max(age,0.)), a=6.2832*r1;
float3 p=float3(cos(a)*420.*r2,sin(a)*420.*r2,lerp(150.,620.,r2))*g*sqrt(Hard);
return on*(p+(W-O)*lerp(.25,1.,g))-(W-O);""", dict({'K': k, 'O': home(m), 'W': node(m, 'WorldPosition')}, **given(m, 'Born', 'Hard', 'Clock'), **cues(m, 'Now', 'Back'))), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def pour_material():
    """The lake running off its sides while it gets up. Each instance waits where a thread of water leaves the skin of the standing animal."""
    m = b.new_material('M_Pour', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('max_world_position_offset_displacement', 5200.)
    k = node(m, 'PerInstanceRandom')
    out(custom(m, 'return float3(.095,.150,.270)*(.4+1.2*frac(K*7.3));', {'K': k}), 'MP_EMISSIVE_COLOR')
    out(custom(m, """
float from=max(O.z+Fold,30.), whole=sqrt(2.*from/981.);
float r1=frac(K*17.31), r2=frac(K*91.7), r3=frac(K*313.1);
float age=frac(r1+Now/(whole*1.1))*whole*1.1, began=Now-age;
float much=smoothstep(.4,3.,began-%.2f)*(1.-smoothstep(5.,13.,began-%.2f));
float on=step(r2,much)*step(age,whole);
float3 q=(W-O)*float3(1,1,1.+age*5.);
return float3((r3-.5)*90.*age-Ahead,(r1-.5)*90.*age,Fold-490.5*age*age)*on+q*on-(W-O);""" % (cue.RISE, cue.RISE), dict({'K': k, 'O': home(m), 'W': node(m, 'WorldPosition')}, **cues(m, 'Now', 'Fold', 'Ahead'))), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def rising_drop():
    """The lake lets go of its water, drop by drop."""
    m = b.new_material('M_RisingDrop', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('max_world_position_offset_displacement', 1300.)
    k = node(m, 'PerInstanceRandom')
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(.5, 1.5, 2.4, 1)), 'MP_EMISSIVE_COLOR')
    out(custom(m, """
float r1=frac(K*17.31), r2=frac(K*91.7);
float u=frac(r1+T*lerp(.022,.075,r2));
float size=smoothstep(0.,.05,u)*(1.-smoothstep(.65,1.,u))*smoothstep(K,K+.12,Lift*1.12);
return float3(sin(T*.6+K*40.)*22.*u,cos(T*.5+K*70.)*22.*u,u*lerp(240.,1100.,r2*r2))+(W-O)*(size-1.);""",
               dict({'K': k, 'T': node(m, 'Time'), 'O': home(m), 'W': node(m, 'WorldPosition')}, **cues(m, 'Lift'))), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def live_star():
    m = b.new_material('M_LiveStar', unlit=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    out(custom(m, 'return lerp(float3(.42,.62,1.),float3(.9,.95,1.),frac(K*7.))*(.30+5.*pow(K,9.))*Bright*lerp(1.,1.25,saturate(Bright-.9));',
               dict({'K': node(m, 'PerInstanceRandom')}, **cues(m, 'Bright'))), 'MP_EMISSIVE_COLOR')
    return finish(m)


def bolt_material():
    m = b.new_material('M_Bolt', unlit=True)
    out(custom(m, 'return float3(15.,22.,40.)*Flash;', cues(m, 'Flash')), 'MP_EMISSIVE_COLOR')
    return finish(m)


def cloak(name, moving):
    """The visitor's cloak: near black cloth whose hem moves a little once they stand."""
    m = b.new_material(name)
    m.set_editor_property('used_with_nanite', True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(.032, .036, .048, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.85), 'MP_ROUGHNESS')
    if moving:
        out(custom(m, """
float low=pow(saturate(1.-P.z/150.),1.6);
return float3(sin(T*1.7+P.y*.05+P.z*.03),sin(T*1.3+P.x*.06+P.z*.04+2.),0.)*low*float3(5.,3.5,0.);""", {'P': node(m, 'WorldPosition'), 'T': node(m, 'Time')}),
            'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def build_materials():
    hide, eyes = live_hide(), live_eyes()
    m = d.slice_materials()
    m.update(Sky1=d.sky_material(lambda x: dict(d.scalars(x, Gather=0., Low=.3), Gain=custom(x, 'return Bright+1.6*Flash;', cues(x, 'Bright', 'Flash'), scalar=True))),
             Star=live_star(), Drop=rising_drop(), Cloak=cloak('M_LiveCloak', True), CloakStill=cloak('M_LiveCloakStill', False), Mirror=mirror(),
             Splash=splash_material(), Spray=spray_material(), Pour=pour_material(), Bolt=bolt_material(), Web=web_material(),
             Maw=flesh_material('M_LiveMaw', 'return float3(.060,.022,.030)*lerp(.25,1.3,saturate(U.y*1.2))*lerp(.6,1.3,f.fbm(P/38.));', .32),
             Teeth=flesh_material('M_LiveTeeth', 'return float3(.40,.37,.31)*lerp(.35,1.,smoothstep(0.,.45,U.y))*lerp(.7,1.1,f.fbm(P/22.));', .38),
             Bone=flesh_material('M_LiveBone', 'return float3(.34,.31,.27)*lerp(.35,1.15,f.fbm(P/55.));', .7),
             Skin=s.instance('MI_LiveSkin', hide, None, dict(Grain=1., Gain=.46, Night=1.)), Horn=s.instance('MI_LiveHorn', hide, None, dict(Gain=.60)),
             HideA=s.instance('MI_LiveHideA', hide, None, dict(Gain=.46)), HideB=s.instance('MI_LiveHideB', hide, None, dict(Gain=.46)),
             Arm=s.instance('MI_LiveArm', hide, None, dict(Gain=.40)), Stump=s.instance('MI_LiveStump', hide, None, dict(Gain=.40, Wound=1.)),
             EyesA=s.instance('MI_LiveEyesA', eyes, None, dict(Which=0.)), EyesB=s.instance('MI_LiveEyesB', eyes, None, dict(Which=1.)))
    return m


# ---------------------------------------------------------------- the place
def mine():
    return [a for a in actors.get_all_level_actors() if a.actor_has_tag(b.TAG)]


def grains(shape, mat, folder, rows, shadow=False, bounds=1.):
    """Instances that bring numbers of their own: rows of (transform, (numbers))."""
    a = b.register(actors.spawn_actor_from_class(ue.Actor, V()), '%s_x%d' % (mat, len(rows)), folder)
    sub, lib = ue.get_engine_subsystem(ue.SubobjectDataSubsystem), ue.SubobjectDataBlueprintFunctionLibrary
    handle, why = sub.add_new_subobject(ue.AddNewSubobjectParams(parent_handle=sub.k2_gather_subobject_data_for_instance(a)[0], new_class=ue.InstancedStaticMeshComponent, blueprint_context=None))
    if not lib.is_handle_valid(handle):
        raise RuntimeError('cannot add instances: %s' % why)
    c = lib.get_associated_object(lib.get_data(handle))
    c.set_static_mesh(shape)
    c.set_material(0, s.M[mat])
    c.set_cast_shadow(shadow)
    if rows and rows[0][1]:
        c.set_editor_property('num_custom_data_floats', len(rows[0][1]))
    c.add_instances([t for t, _ in rows], False, True)
    for i, (_, numbers) in enumerate(rows):
        for j, v in enumerate(numbers):
            c.set_custom_data_value(i, j, v, False)
    c.set_editor_property('bounds_scale', bounds)
    c.set_editor_property('visible_in_ray_tracing', False)  # rays do not know that the material hides what is not flying: in the mirror all of it would lie on the water
    return c


VISITOR = []  # (actor, first second, last second)
PIECES, BOLTS = [], []


def build_place():
    """What the round lake of build_dragon.py becomes for this film."""
    d.build_lake()
    gone = 0
    for a in mine():
        label, folder, p = a.get_actor_label(), str(a.get_folder_path()), a.get_actor_location()
        near = abs(p.y - cue.AXIS) < 2700 and p.x > 7000
        shore = label in ('Ledge', 'LedgeRock', 'FallenDrum') or folder.endswith(('/Lake', '/Way', '/Stones'))  # bed, banks, paving, pebbles: all of it gives way to the mirror
        if shore or label == 'RoofRock' or folder.endswith('/Fire') or folder.endswith('/Ring') and p.x > 1000 or near and (folder.endswith('/City') or label == 'LakeWall'):
            actors.destroy_actor(a)
            gone += 1
        elif label == 'SM_Wanderer':
            a.set_actor_location(V(*views.WHO), False, False)
            VISITOR.append((a, cue.start('Behind'), None))
    ue.log('SIOFRA %d things cleared away' % gone)
    # No lamp may shine on the mirror itself: each would leave a glaring spot in it where only the thing it lights should be seen
    b.put('Plane', 'Mirror', 'Lake', (6000, 0, 0), (60000, 60000, 100), label='Mirror', shadow=False).static_mesh_component.set_lighting_channels(False, False, True)
    t = []  # stars high over the visitor, for the mirror under their feet
    for _ in range(520):
        p = R(-4200, 900), R(-4800, 5000), R(3600, 9500)
        if all(math.dist(p, e) > 2600 for e in d.CLOSE_UPS):
            k = p[2] * (.55 + 1.7 * d.rng.random() ** 9) / 57800.
            t.append(ue.Transform(V(*p), rot(), V(k, k, k)))
    s.scatter(b.SHAPES['Sphere'], 'Star', 'Stars', t, shadow=False)
    s.fire(*views.FIRE)
    for a in mine():
        if a.get_actor_label() == 'FireLight':  # the mist belongs to the stars: a fire that lit all of it would turn the night into a sunrise
            a.point_light_component.set_editor_property('volumetric_scattering_intensity', .10)
        elif a.get_actor_label() == 'FlameReflection':  # the mirror works out the flame itself
            actors.destroy_actor(a)

    # A figure of its own for every frame of getting up. From one kind of figure to another only where the picture is cut, or it would jump
    lo, hi = cue.GETS_UP
    if rm.STEPS != round((hi - lo) * FPS):
        raise RuntimeError('ruin_mesh.STEPS should be %d' % round((hi - lo) * FPS))
    VISITOR.append((d.part('SM_Lying', 'CloakStill', 'Visitor', views.WHO).get_owner(), 0., cue.start('Alone')))
    for i in range(rm.STEPS):
        VISITOR.append((d.part('SM_Rise%02d' % i, 'CloakStill', 'Visitor', views.WHO).get_owner(), lo + i / float(FPS) if i else cue.start('Alone'),
                        lo + (i + 1) / float(FPS) if i + 1 < rm.STEPS else cue.start('Behind')))

    for c in range(len(cue.COLUMNS)):
        x, y = events.spot(c)
        s.place(s.G['SM_Plinth'], 'Stone', 'Temple', x, y, -62, rot(R(-1.5, 1.5), R(-1.5, 1.5), R(-5, 5)))
        for i in range(rm.PIECES):
            part = d.part('SM_Shard%d' % i, 'Stone', 'Temple')
            part.set_mobility(ue.ComponentMobility.MOVABLE)
            PIECES.append((part.get_owner(), c, i))
    for i in range(len(cue.BOLTS)):
        c = d.part('SM_Bolt%d' % i, 'Bolt', 'Lightning', views.bolt(i), rot(0, 0, 90 if i == 0 else 0), 1., False)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        BOLTS.append(c.get_owner())


def build_water():
    """Everything that is thrown up, runs off or lets go."""
    blows = [(t, x, y, k, 0.) for t, x, y, k in events.hits()] + [(t, x, y, k, 1.) for t, x, y, k in events.hits(False) if t < events.length() - 1.5]
    drops, mist = [], []
    for t, x, y, hard, clock in blows:
        for _ in range(int(30 + 120 * hard)):  # many and small: a few large ones look like petals, and white dots like snow
            k = R(.010, .024) + .045 * hard * d.rng.random() ** 4
            drops.append((ue.Transform(V(x + R(-150, 150) * hard, y + R(-150, 150) * hard, 2), rot(), V(k, k, k)), (t + R(0, .10), hard, clock)))
        for _ in range(2 + int(3 * hard)):
            k = R(3.5, 7.) * (.4 + hard)
            mist.append((ue.Transform(V(x + R(-120, 120), y + R(-120, 120), 20), rot(R(0, 360), R(-80, 80), R(0, 360)), V(k, k, k)), (t + R(0, .15), hard, clock)))
    ball = b.SHAPES['Sphere']
    grains(ball, 'Splash', 'Water', drops, bounds=1.1)
    grains(ball, 'Spray', 'Water', mist, bounds=1.1)

    run = []
    for p in views.points()['pour']:
        x, y, z = views.stage(p)
        for _ in range(3):  # threads, not a curtain in front of its chest
            k = R(.025, .07)
            run.append((ue.Transform(V(x + R(-60, 60), y + R(-60, 60), z), rot(), V(k, k, k * 1.6)), ()))
    grains(ball, 'Pour', 'Water', run, bounds=1.1)
    t = []
    for _ in range(1500):
        a, far = R(0, 2 * math.pi), 260 + 4600 * d.rng.random() ** 1.25
        x, y = far * math.cos(a) - 200, far * math.sin(a)
        if x > -600:  # not in front of the lens
            k = R(.006, .019) * (1 + far / 2600.)
            t.append(ue.Transform(V(x, y, 2), rot(), V(k, k, k * R(1.2, 3.4))))
    c = s.scatter(ball, 'Drop', 'Lake', t, shadow=False)
    c.set_editor_property('bounds_scale', 2.)
    c.set_editor_property('visible_in_ray_tracing', False)
    ue.log('SIOFRA %d drops, %d veils of spray, %d threads of water' % (len(drops), len(mist), len(run)))


# ---------------------------------------------------------------- the animal
def exact():
    """How the bones are packed. Unreal's default allows .01 cm at 3 cm from a joint; here the skin is half a metre away and the actor twelve times
    as large, so slow turns came out in steps of up to 2.4 cm and the heads twitched. squash_probe.py measures it."""
    path = HOME + '/ACL_Exact'
    fine = ue.load_asset(path) if assets.does_asset_exist(path) else assets.duplicate_asset('/ACLPlugin/ACLAnimBoneCompressionSettings', path)
    want = dict(ErrorThreshold=.0002, DefaultVirtualVertexDistance=100., SafeVirtualVertexDistance=100.)  # C++ names: the plugin has no Python wrapper
    codec = fine.get_editor_property('codecs')[0]
    if any(abs(codec.get_editor_property(k) - v) > 1e-7 for k, v in want.items()):
        for k, v in want.items():
            codec.set_editor_property(k, v)
        assets.save_loaded_asset(fine, False)
    return fine


def import_rigs():
    """{name: (skeletal mesh, animation)}; only files whose content changed are read again."""
    res = {}
    for path in sorted(glob.glob(SOURCE + 'SK_*.glb')):
        name = os.path.splitext(os.path.basename(path))[0]
        folder = HOME + '/' + name
        with open(path, 'rb') as f:
            digest = hashlib.md5(f.read()).hexdigest()
        mesh = (s.load_all(folder, ue.SkeletalMesh) or [None])[0]
        if not mesh or assets.get_metadata_tag(mesh, 'source_md5') != digest:
            if mesh:
                assets.delete_directory(folder)
            t = ue.AssetImportTask()
            for k, v in dict(filename=path, destination_path=folder, automated=True, replace_existing=True, save=False, async_=False).items():
                t.set_editor_property(k, v)
            b.tools.import_asset_tasks([t])
            mesh = s.load_all(folder, ue.SkeletalMesh)[0]
            assets.set_metadata_tag(mesh, 'source_md5', digest)
            assets.save_directory(folder, False, True)
            ue.log('SIOFRA imported ' + name)
        clip = s.load_all(folder, ue.AnimSequence)[0]
        fine = exact()
        if ue.AnimationLibrary.get_bone_compression_settings(clip) != fine:
            ue.AnimationLibrary.set_bone_compression_settings(clip, fine)
            assets.save_loaded_asset(clip, False)
        res[name] = mesh, clip
        ue.log('SIOFRA %s: clip %.2f s, bounds %s' % (name, clip.get_play_length(), mesh.get_bounds().box_extent))
    return res


BODY = {}


def build_aldreth():
    mouth = dict(Maw='Maw', Teeth='Teeth')
    looks = dict(SK_TwinBody=dict(Skin='Skin', Horn='Horn'), SK_TwinHeadA=dict(mouth, Hide='HideA', Eyes='EyesA'), SK_TwinHeadB=dict(mouth, Hide='HideB', Eyes='EyesB'),
                 SK_TwinWings=dict(Arm='Arm', Web='Web', Claw='Horn', Stump='Stump', Bone='Bone'))
    for name, (mesh, clip) in import_rigs().items():
        a = b.register(actors.spawn_actor_from_class(ue.SkeletalMeshActor, V(*views.AT), rot(0, 0, views.YAW)), name, 'Aldreth')
        a.set_actor_scale3d(V(views.TALL, views.TALL, views.TALL))
        c = a.skeletal_mesh_component
        c.set_skinned_asset_and_update(mesh)
        for i, slot in enumerate(mesh.get_editor_property('materials')):
            label = str(slot.get_editor_property('material_slot_name'))
            hit = [v for k, v in looks[name].items() if label.startswith(k)]
            if not hit:
                raise RuntimeError('unknown slot %s on %s' % (label, name))
            c.set_material(i, s.M[hit[0]])
        c.set_editor_property('bounds_scale', 2.5)
        c.set_editor_property('visibility_based_anim_tick_option', ue.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        BODY[name] = a, clip


# ---------------------------------------------------------------- light
LAMPS = {}
FLOW = {}  # lamp: ([(frame, power)], what it follows, where it hangs)


def flow(keys, power):
    """Keys of a light whose power eases from one (second, share) to the next."""
    times = sorted({int(t * FPS) for t, _ in keys} | {int((u[0] + (v[0] - u[0]) * k / 8.) * FPS) for u, v in zip(keys, keys[1:]) for k in range(9)})
    return [(f, power * cue.at(keys, f / float(FPS))) for f in times]


def build_lamps():
    def lamp(label, at, power, radius, col, aim, cone, when, follow=None):
        LAMPS[label] = d.lamp('Aldreth', label, at, 0., radius, col, aim=aim, cone=cone)
        FLOW[label] = flow(when, power), follow, at

    cold, soft, end = (.24, .58, 1.), (.50, .70, 1.), cue.END

    def only(*rows):
        """Keys of a lamp that burns in some pictures only: (shot, share) or (shot, share at its beginning, share at its end)."""
        keys = [(0., 0.)]
        for name, *much in rows:
            a, z = cue.start(name), cue.stop(name)
            if keys[-1][0] == a:  # straight after another one
                keys.pop()
            else:
                keys.append((a - F, 0.))
            keys += [(a, much[0]), (z - F, much[-1]), (z, 0.)]
        return tuple(keys)
    S, F = cue.start, .033  # one frame
    back, flank = views.stage((.9, 0., 2.2)), views.stage((.4, .8, 1.3))
    lamp('VisitorRim', (5200, -1700, 4200), 4200, 12000, (.46, .66, 1.), (-300, 100, 0), 34., ((0., 1.), (S('Behind') - F, 1.), (S('Behind'), 0.)))
    lamp('LyingRim', (330, 640, 330), 190, 2400, (.40, .66, 1.), views.WHO, 26., ((0., 1.), (S('Behind') - F, 1.), (S('Behind'), 0.)) + only(('Last', 1.2))[1:])
    lamp('VisitorOnly', (-420, 1150, 520), 4600, 2600, (.52, .74, 1.), views.plus(views.WHO, (0, 0, 60)), 22., only(('Above', .05), ('Alone', .13, .75), ('Last', .09)))
    LAMPS['VisitorOnly'].set_lighting_channels(False, True, False)  # an edge of starlight on the visitor that leaves the stones alone
    for a, _, _ in VISITOR:
        a.static_mesh_component.set_lighting_channels(True, True, False)
    wakes = S('Name') - 3.  # the other one
    lamp('UnderFill', (2700, -520, 130), 4800, 11000, (.40, .62, 1.), back, 24., ((S('Roar') - 2., 0.), (S('Roar'), 1.), (S('Dead') - F, 1.), (S('Dead'), 0.)) + only(('Night', .35))[1:], 'skullA')
    lamp('BackRim', (15600, -5600, 9800), 42000, 17000, cold, back, 46., ((30., 1.), (S('Profile'), 1.), (S('Spires'), .8), (wakes, 1.), (wakes + 5., 1.5), (end, 1.5)))
    lamp('WingLight', (14200, 4800, 11500), 34000, 17000, (.40, .50, 1.), views.stage((.6, -1.5, 4.2)), 52., ((30., .4), (cue.RISE, .4), (S('Roar'), 1.), (wakes, .8), (wakes + 5., 1.4), (end, 1.4)))
    lamp('HeadFill', (-1500, -5200, 5200), 9500, 14000, soft, back, 26., ((S('Hide'), 0.), (S('Profile'), .6), (cue.RISE, 1.), (end, 1.)), 'skullA')
    lamp('SleeperFill', (-800, 5400, 3600), 4200, 13000, (.46, .66, 1.), back, 26., ((S('Hide'), 0.), (S('Profile'), .6), (cue.RISE, 1.), (wakes, 1.), (wakes + 5., 2.2), (end, 2.2)), 'skullB')
    lamp('ChestFill', (2400, -900, 260), 3800, 10000, (.34, .56, 1.), views.stage((1.3, 0., 1.4)), 34., ((S('Spires'), 0.), (S('Spires') + 6., 1.), (end, 1.)))
    def beside(ahead, out_, up):
        """A lamp that travels with the lens of the close pass: (second) -> where it hangs, what it shines at."""
        def at(t):
            eye, skin, _ = views.VIEWS['Hide']((t - S('Hide')) / (cue.stop('Hide') - S('Hide')), t)
            return views.plus(eye, (ahead, out_, up)), skin
        return at
    lamp('FlankLight', views.stage((2.3, 2.5, 2.9)), 560, 7000, soft, flank, 40., only(('Hide', 1.)), beside(-1000., -900., 1200.))
    lamp('FlankFill', views.stage((2.3, 2.5, 2.9)), 700, 5000, (.34, .50, 1.), flank, 56., only(('Hide', 1.)), beside(700., -500., -150.))
    lamp('FaceFill', (-1500, 900, 1500), 2000, 7000, (.40, .62, 1.), back, 18., only(('Speak', 1.)), 'skullA')  # from the side of the lens, or nobody sees its mouth move
    lamp('SideFill', (3000, -9000, 5200), 15000, 15000, soft, views.stage((.7, 0., 1.6)), 38., only(('Dead', 1.)))
    lid = views.held('eyeLB', 129.)
    lamp('LidFill', views.plus(lid, (-1500, -1900, 1500)), 420, 5000, (.46, .66, 1.), lid, 36., only(('Eye', 1.)))
    for i, t in enumerate(cue.BOLTS):
        x, y, _ = views.bolt(i)
        label = 'BoltLight%d' % i
        LAMPS[label] = d.lamp('Lightning', label, (x, y, 5200), 0., 26000, (.62, .78, 1.), size=600.)
        LAMPS[label].set_editor_property('volumetric_scattering_intensity', .25)
        rows = [(int(t * FPS) - 1, 0.)] + [(int(t * FPS) + f, 260000. * cue.flash(t + f / float(FPS))) for f in range(13)] + [(int(t * FPS) + 13, 0.)]
        FLOW[label] = rows, None, None
    for which in 'AB':
        body = BODY['SK_TwinHead' + which][0].skeletal_mesh_component
        for i in (0, 1):
            label = 'EyeGlow%s%d' % (which, i)
            c = LAMPS[label] = d.lamp('Aldreth', label, (0, 0, 0), 0., 700, size=30.)
            rule = ue.AttachmentRule
            if not c.get_owner().root_component.attach_to_component(body, 'eye%d' % i, rule.SNAP_TO_TARGET, rule.KEEP_RELATIVE, rule.KEEP_WORLD, False):
                raise RuntimeError('cannot attach ' + label)
            FLOW[label] = flow(cue.TRACKS['Eye' + which], 1.3), None, None  # any more and the lids burn out
    named = {a.get_actor_label(): a for a in mine()}
    q = named['Grade'].get_editor_property('settings')
    for k, v in dict(motion_blur_amount=.45, motion_blur_max=4., lumen_max_trace_distance=32000.).items():  # so far away the cliffs still stand in the mirror
        q.set_editor_property('override_' + k, True)
        q.set_editor_property(k, v)
    named['Grade'].set_editor_property('settings', q)
    named['CaveMist'].component.set_fog_max_opacity(1.)
    # The mirror shows the picture of the sky that StarAmbient takes. At the usual 128 its stars are smears; and mist in it would be counted three times over,
    # as a glare above the hills: this light is far stronger than the sky it stands for, and the mirror adds the mist by itself
    named['StarAmbient'].light_component.set_editor_property('cubemap_resolution', 2048)
    named['StarAmbient'].light_component.set_intensity(4.5)
    named['CaveMist'].component.set_editor_property('visible_in_reflection_captures', False)
    for a in mine():  # nothing but sky in that picture: a lit rock in it would hang in the mirror as a white patch, with nothing above it
        if a.get_actor_label() != 'StarCeiling':
            for c in a.get_components_by_class(ue.PrimitiveComponent):
                c.set_editor_property('visible_in_reflection_captures', False)
                # Nanite reads that flag and never uses it (IsPrimitiveShown in NaniteInstanceCulling.usf, 5.6): the far piers, the only bright things there, go without
                if str(a.get_folder_path()).endswith('/City') and isinstance(c, ue.StaticMeshComponent):
                    c.set_editor_property('disallow_nanite', True)


# ---------------------------------------------------------------- the sequence
def keyed(channel, rows):
    for f, v in rows:
        channel.add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE, ue.MovieSceneKeyInterpolation.LINEAR)


def section(track, first=0, last=FRAMES):
    x = track.add_section()
    x.set_range(first, last)
    return x


def float_track(binding, name, path, rows):
    t = binding.add_track(ue.MovieSceneFloatTrack)
    t.set_property_name_and_path(name, path)
    keyed(section(t).get_all_channels()[0], rows)


def shown(binding, rows):
    """rows: (frame, is it there)"""
    channel = section(binding.add_track(ue.MovieSceneVisibilityTrack)).get_all_channels()[0]
    for f, v in rows:
        channel.add_key(ue.FrameNumber(f), v, 0., ue.MovieSceneTimeUnit.DISPLAY_RATE)


def thinned(rows):
    """Only the keys that say something new, and the last of a rest."""
    res = []
    for i, (f, v) in enumerate(rows):
        if i in (0, len(rows) - 1) or abs(v - rows[i - 1][1]) > 1e-4 or abs(rows[i + 1][1] - v) > 1e-4:
            res.append((f, v))
    return res


def moved(binding, rows, scale=None):
    """rows: (frame, (x, y, z, roll, pitch, yaw))"""
    move = section(binding.add_track(ue.MovieScene3DTransformTrack)).get_all_channels()
    for j in range(6):
        keyed(move[j], thinned([(f, v[j]) for f, v in rows]))
    if scale:
        for j in range(6, 9):
            keyed(move[j], [(0, scale)])


def build_sequence():
    path = HOME + '/LS_AldrethWakes'
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    q = b.tools.create_asset('LS_AldrethWakes', HOME, ue.LevelSequence, ue.LevelSequenceFactoryNew())
    q.set_display_rate(ue.FrameRate(FPS, 1))
    q.set_playback_start(0)
    q.set_playback_end(FRAMES)

    here = int(cue.HERE_FROM * FPS)
    for a, clip in BODY.values():
        who = q.add_possessable(a)
        part = section(who.add_track(ue.MovieSceneSkeletalAnimationTrack))
        p = part.get_editor_property('params')
        p.set_editor_property('animation', clip)
        part.set_editor_property('params', p)
        shown(who, [(0, False), (here, True)])

    for a, first, last in VISITOR:
        lo, hi = int(round(first * FPS)), None if last is None else int(round(last * FPS))
        shown(q.add_possessable(a), ([(0, False)] if lo else []) + [(lo, True)] + ([(hi, False)] if hi else []))

    steps = range(0, FRAMES + 1, 2)
    fallen = [[events.pieces(c, f / float(FPS)) for f in steps] for c in range(len(cue.COLUMNS))]
    for a, c, i in PIECES:
        moved(q.add_possessable(a), [(f, row[i]) for f, row in zip(steps, fallen[c])])
    for a, t in zip(BOLTS, cue.BOLTS):
        f = int(t * FPS)
        shown(q.add_possessable(a), [(0, False), (f, True), (f + 10, False)])

    clock = q.add_track(ue.MovieSceneMaterialParameterCollectionTrack)
    clock.set_editor_property('mpc', MPC)
    part = section(clock)
    ticks = q.get_tick_resolution()
    per = ticks.numerator // ticks.denominator // FPS
    for name in NAMES:
        for f, v in thinned([(f, value(name, f / float(FPS))) for f in range(FRAMES + 1)]):
            part.add_scalar_parameter_key(name, ue.FrameNumber(f * per), v)

    mist = q.add_possessable([a for a in mine() if a.get_actor_label() == 'CaveMist'][0].component)
    float_track(mist, 'FogDensity', 'FogDensity', thinned([(f, cue.at(cue.TRACKS['Mist'], f / float(FPS))) for f in range(FRAMES + 1)]))
    tint = mist.add_track(ue.MovieSceneColorTrack)
    tint.set_property_name_and_path('FogInscatteringLuminance', 'FogInscatteringLuminance')
    channels = section(tint).get_all_channels()
    a, z, c, e = cue.WHITE
    keys = ((0., 0.), (a - 4., 0.), (z, 1.), (c, 1.), (e, 0.), (cue.END, 0.))
    for j, (night, blank) in enumerate(((.050, .30), (.088, .43), (.235, .78), (1., 1.))):
        keyed(channels[j], thinned([(f, night + (blank - night) * cue.at(keys, f / float(FPS))) for f in range(FRAMES + 1)]))

    for label, (rows, follow, at) in FLOW.items():
        c = LAMPS[label]
        float_track(q.add_possessable(c), 'Intensity', 'Intensity', rows)
        if callable(follow):
            rows = []
            for f in range(int(cue.start('Hide') * FPS), int(cue.stop('Hide') * FPS) + 1, 3):
                here_, there = follow(f / float(FPS))
                r = ue.MathLibrary.find_look_at_rotation(V(*here_), V(*there))
                rows.append((f, tuple(here_) + (r.roll, r.pitch, r.yaw)))
            moved(q.add_possessable(c.get_owner()), rows)
        elif follow:
            turns = [(f, ue.MathLibrary.find_look_at_rotation(V(*at), V(*views.soft(follow, f / float(FPS))))) for f in range(0, FRAMES + 1, 10)]
            moved(q.add_possessable(c.get_owner()), [(f, at + (r.roll, r.pitch, r.yaw)) for f, r in turns])

    cuts = q.add_track(ue.MovieSceneCameraCutTrack)
    for i, (name, first) in enumerate(cue.SHOTS):
        lo, hi = int(first * FPS), int(cue.shot_end(i) * FPS)
        eye, turn, focal = views.view(i, first)
        label = 'Cine_%02d_%s' % (i + 1, name)
        s.cam(label, eye, views.plus(eye, (100, 0, 0)), focal)
        a = [x for x in mine() if x.get_actor_label() == label][0]
        a.set_actor_rotation(rot(*turn), False)
        c = a.get_cine_camera_component()
        plate = c.get_editor_property('filmback')
        plate.set_editor_property('sensor_width', 36.)
        plate.set_editor_property('sensor_height', 20.25)
        c.set_editor_property('filmback', plate)
        who = q.add_possessable(a)
        move = section(who.add_track(ue.MovieScene3DTransformTrack), lo, hi).get_all_channels()
        path_ = [(f, views.view(i, f / float(FPS))) for f in range(lo, hi + 1)]
        for j in range(3):
            keyed(move[j], [(f, v[0][j]) for f, v in path_])
            keyed(move[3 + j], [(f, v[1][j]) for f, v in path_])
        cut = section(cuts, lo, hi)
        cut.set_camera_binding_id(q.get_binding_id(who))
    assets.save_loaded_asset(q, False)


# ---------------------------------------------------------------- how it is rendered
# Mist also in the mirror, or it would give away what the mist still hides; every pixel of it traced; nothing dropped for being behind the lens
MIRRORS = {'r.Lumen.SampleFog': 1., 'r.Lumen.Reflections.DownsampleFactor': 1., 'r.Lumen.Reflections.ScreenTraces': 0., 'r.RayTracing.Culling': 0.}


def build_presets():
    folder = ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()) + 'Movie/'
    span = os.environ.get('SIOFRA_RANGE', '')
    for name, size, kind, spatial, warm in (('Draft', (640, 360), ue.MoviePipelineImageSequenceOutput_JPG, 1, 16), ('Final', (1920, 1080), ue.MoviePipelineImageSequenceOutput_PNG, 1, 48)):
        path = HOME + '/MRQ_' + name
        if assets.does_asset_exist(path):
            assets.delete_asset(path)
        c = b.tools.create_asset('MRQ_' + name, HOME, ue.MoviePipelinePrimaryConfig, ue.MoviePipelinePrimaryConfigFactory())
        o = c.find_or_add_setting_by_class(ue.MoviePipelineOutputSetting)
        o.output_directory = ue.DirectoryPath(folder + name)
        o.file_name_format = 'f.{frame_number}'
        o.output_resolution = ue.IntPoint(*size)
        o.zero_pad_frame_numbers = 4
        if span:
            lo, hi = (int(float(x) * FPS) for x in span.split('-'))
            o.use_custom_playback_range, o.custom_start_frame, o.custom_end_frame = True, lo, hi
        c.find_or_add_setting_by_class(ue.MoviePipelineDeferredPassBase)
        c.find_or_add_setting_by_class(kind)
        c.find_or_add_setting_by_class(ue.MoviePipelineGameOverrideSetting)
        more = c.find_or_add_setting_by_class(ue.MoviePipelineConsoleVariableSetting)
        for k, v in MIRRORS.items():
            more.add_or_update_console_variable(k, v)
        aa = c.find_or_add_setting_by_class(ue.MoviePipelineAntiAliasingSetting)
        aa.spatial_sample_count, aa.temporal_sample_count = spatial, 1
        aa.engine_warm_up_count, aa.render_warm_up_count = 4, warm
        assets.save_loaded_asset(c, False)


def main():
    global MPC
    MPC = collection()
    b.open_level()
    s.G = s.import_generated()
    s.S = s.load_scans()
    b.M = s.M = build_materials()
    d.ACTS, d.WHO = (1,), views.WHO
    d.CLOSE_UPS = tuple(views.view(views.shot_at(t / 2.), t / 2.)[0] for t in range(int(cue.END * 2)))
    for step in (build_place, d.build_light, build_aldreth, build_water, build_lamps, build_sequence, build_presets):
        step()
        ue.log('SIOFRA step done: ' + step.__name__)
    for name in ('MI_FlyingStone', 'M_FlyingStone', 'M_FallingStar', 'M_DragonGas'):  # made by the first version of this script, used by nothing now
        if assets.does_asset_exist(b.MATS + '/' + name):
            assets.delete_asset(b.MATS + '/' + name)
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + b.MAP)
    ue.log('SIOFRA cine saved, actors: %d' % len(actors.get_all_level_actors()))


main()
