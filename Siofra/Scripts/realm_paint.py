"""What the two kilometres before the bank are painted with: those of river mud and what they hold, sparks and drops, wood, roots, reeds, lamps, mist.
Used by build_fight.py and build_realm.py inside Unreal Editor 5.6; everything goes to /Game/Journey/Fight/Materials.
"""
import hashlib

import unreal as ue

import build_ancestor as k
import build_fire as burns

b, s = k.b, k.s
node, custom, out, finish, NOISE = b.node, b.custom, b.out, b.finish, k.NOISE
HOME = '/Game/Journey/Fight'
FLAME = (150., 150., 130.)  # the box round the fire of a pyre, as in realm_props.py


def picture(m, name):
    """A scanned texture for a Custom node, which samples it itself."""
    t = s.tex(name)
    return node(m, 'TextureObject', texture=t, sampler_type=getattr(ue.MaterialSamplerType, 'SAMPLERTYPE_' + s.kind_of(t)))


# ---------------------------------------------------------------- those of river mud
# The figure at rest: p in metres, n, how open to the sky, a number of its own (foe_mesh.py). The textures lie on it from three sides
REST = NOISE + """
struct G {
  float3 on(Texture2D t,SamplerState q,float3 p,float3 w,float m){ return Texture2DSample(t,q,p.yz/m).rgb*w.x+Texture2DSample(t,q,p.xz/m).rgb*w.y+Texture2DSample(t,q,p.xy/m).rgb*w.z; }
  float3 bent(Texture2D t,SamplerState q,float3 p,float3 w,float m){
    float2 x=UnpackNormalMap(Texture2DSample(t,q,p.yz/m)).xy*w.x, y=UnpackNormalMap(Texture2DSample(t,q,p.xz/m)).xy*w.y, z=UnpackNormalMap(Texture2DSample(t,q,p.xy/m)).xy*w.z;
    return float3(0,x.x,x.y)+float3(y.x,0,y.y)+float3(z.x,z.y,0);
  }
} g;
float3 p=float3(A.x,A.y,B.x), n=float3(C.x,C.y,sqrt(saturate(1.-dot(C.xy,C.xy))));
float3 w=pow(abs(n)+.001,4.); w/=dot(w,1.);
float sky=saturate(D.x), own=D.y;
float3 L=float3(.3,.59,.11);
"""
# From the figure at rest to the figure as it stands now: what is small and flat turns with the triangle it lies on
TURN = """
#if PIXELSHADER && !USE_FORCE_TEXTURE_MIP
float3 px=ddx(p)*1000., py=ddy(p)*1000., Px=ddx(P), Py=ddy(P);
d-=n*dot(d,n);
float xx=dot(px,px), xy=dot(px,py), yy=dot(py,py), det=xx*yy-xy*xy;
if(det<1e-3*xx*yy+1e-12) return N;
float2 le=float2(dot(d,px),dot(d,py)), mix_=float2(yy*le.x-xy*le.y,xx*le.y-xy*le.x)/det;
float3 to=mix_.x*Px+mix_.y*Py;
to*=length(d)/max(length(to),1e-5);
return normalize(N+to*fade);
#else
return N;
#endif
"""


# A great one that is dead goes to pieces (ASiofraFoe::Scatter): Gone from 0 to 1, limbs first, the chest last. order: when a place goes; what is about to go glows
GOING = NOISE + """
float3 p=float3(A.x,A.y,B.x), h=p-float3(0.,-.02,1.28);
float order=.62*saturate((f.fbm(p*11.)-.24)/.52)+.38*saturate(1.-length(h)/1.35)+.05*f.n(p*90.), left=order+.03-Gone*1.12;
"""


def going(m, glow=None):
    """Makes a material one of those that go to pieces; glow: the node with the light it has anyway."""
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_MASKED)
    pins = {key: node(m, 'TextureCoordinate', coordinate_index=i) for i, key in enumerate('AB')}
    pins['Gone'] = node(m, 'ScalarParameter', parameter_name='Gone', default_value=0.)
    out(custom(m, GOING + 'return left>0.?1.:0.;', pins, scalar=True), 'MP_OPACITY_MASK')
    pins['L'] = glow or node(m, 'Constant3Vector', constant=ue.LinearColor(0, 0, 0, 1))
    out(custom(m, GOING + 'float e=saturate(1.-left/.085)*step(.002,Gone); return L+(float3(.10,.62,1.25)*e+float3(1.5,2.6,3.4)*pow(e,5.))*1.6;', pins), 'MP_EMISSIVE_COLOR')


def body(title, color, bump, rough, pictures, glow=None, more=(), two_sided=False, metal=None, spec=.4, gone=False):
    """color, rough, metal, glow: HLSL after REST; bump: HLSL that sets d, how far the normal leans (at rest). Makes a second one, <title>Gone, for those that go to pieces: a mask
    costs something on everybody who wears it, so only the dead do."""
    if not gone:
        body(title + 'Gone', color, bump, rough, pictures, glow, more, two_sided, metal, spec, True)
    m = b.new_material(title, two_sided=two_sided)
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('tangent_space_normal', False)
    pins = {key: node(m, 'TextureCoordinate', coordinate_index=i) for i, key in enumerate('ABCD')}
    pins.update({key: picture(m, name) for key, name in pictures.items()})
    pins['Nw'] = node(m, 'VertexNormalWS')
    pins['T'] = node(m, 'Time')
    for name, value in more:
        pins[name] = node(m, 'ScalarParameter', parameter_name=name, default_value=value)
    out(custom(m, REST + color, pins), 'MP_BASE_COLOR')
    out(custom(m, REST + rough, pins, scalar=True), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=spec), 'MP_SPECULAR')
    if metal:
        out(custom(m, REST + metal, pins, scalar=True), 'MP_METALLIC')
    light = custom(m, REST + glow, pins) if glow else None
    if gone:
        going(m, light)
    elif light:
        out(light, 'MP_EMISSIVE_COLOR')
    here = node(m, 'WorldPosition')
    here.set_editor_property('world_position_shader_offset', ue.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    out(custom(m, REST + 'float fade=saturate(1.3-length(P)/2600.); float3 d=0;\n' + bump + TURN, dict(pins, N=pins['Nw'], P=here)), 'MP_NORMAL')
    return finish(m)


GRAIN = """
float3 q=p*float3(150.,150.,26.);                                   // the strands run along the limbs
float e=.35, at=f.n(q), a2=f.n(q*2.7+9.);
"""
STRANDS = GRAIN + 'float line_=at*.62+a2*.38;\n'


def mud():
    skin = STRANDS + """
float3 wet=g.on(M,MSampler,p,w,.55), moss=g.on(K,KSampler,p+3.,w,.42);
float lum=dot(wet,L), pale=dot(moss,L), big=f.fbm(p*5.5);
float clay=smoothstep(.22,.66,B.y+(lum-.28)*.9+(big-.5)*.5);        // where mud still covers the roots
"""
    return body('M_FoeMud', skin + """
float3 root=lerp(float3(.022,.017,.014),float3(.235,.190,.140),smoothstep(.25,.80,line_)*smoothstep(.15,.65,big+.15));
float3 earth=lerp(float3(.030,.026,.022),float3(.165,.140,.108),saturate(lum*2.1));
float3 c=lerp(root,earth,clay);
c=lerp(c,float3(.030,.056,.040)*(.4+3.2*pale),smoothstep(.45,.80,Nw.z*.55+big*.75)*.75*step(own,.2));      // what grows on its shoulders
c=lerp(c,lerp(float3(.040,.052,.030),float3(.150,.112,.074),frac(own*7.3)),step(.2,own));                 // threads and weed
c*=lerp(.50,1.,smoothstep(.05,.75,p.z));                                                                  // it has stood in the water
return c*lerp(.10,1.,pow(sky,1.4));""",
                GRAIN + """
float3 up=float3(f.n(q+float3(e,0,0)),f.n(q+float3(0,e,0)),f.n(q+float3(0,0,e)))-at;
d=g.bent(MN,MNSampler,p,w,.55)*.75-up/e*float3(.42,.42,.10)*(1.-.7*saturate(B.y))*step(own,.2);
""",
                skin + 'float r=lerp(.68,lerp(.30,.58,saturate(lum*2.4)),clay); return lerp(r,.42,step(.2,own))-.12*smoothstep(.7,.1,p.z);',
                dict(M='brown_mud_Diffuse', K='mossy_rock_Diffuse', MN='brown_mud_nor_dx'),
                # The light in the chest falls on the inside of the basket round it
                'float3 h=(p-float3(0.,-.025,1.31))*float3(1.,1.1,.85); return float3(.10,.42,.80)*exp(-dot(h,h)/.017)*pow(1.-sky,1.5)*.9;', spec=.45)


def stone():
    skin = """
float3 a=g.on(M,MSampler,p,w,.85), c2=g.on(K,KSampler,p+1.7,w,.60);
float lum=dot(a,L), pale=dot(c2,L), big=f.fbm(p*4.+own*9.), cut=saturate((1.-sky)*2.2);
"""
    return body('M_FoeStone', skin + """
float3 c=lerp(.16,lerp(lum,pale,.5),1.1)*float3(.78,.86,.98)*lerp(.62,1.12,big);
c=lerp(c,float3(.040,.058,.036)*(.4+3.*pale),smoothstep(.50,.74,big+.25*(pale-.3))*.65);
return c*lerp(1.,.22,cut);""", 'd=g.bent(MN,MNSampler,p,w,.85)*.9+g.bent(KN,KNSampler,p+1.7,w,.60)*.7;\n', skin + 'return lerp(.62,.86,pale*2.)-.18*smoothstep(.55,.35,big);',
                dict(M='marble_rock_01_Diffuse', K='mossy_rock_Diffuse', MN='marble_rock_01_nor_dx', KN='mossy_rock_nor_dx'),
                # What is cut into it is not quite dark
                skin + 'float breath=.55+.45*sin(T*1.3+p.z*7.+own*20.); return float3(.050,.260,.520)*pow(cut,2.)*smoothstep(.40,.62,f.fbm(p*7.+3.))*(.35+.65*breath)*.55;')


def iron():
    skin = 'float rust=f.fbm(p*21.+own*13.), fine=f.fbm(p*float3(90.,90.,60.)), old=smoothstep(.36,.62,rust+.35*(fine-.5));\n'
    return body('M_FoeIron', skin + 'return lerp(float3(.30,.31,.33)*(.6+.6*fine),lerp(float3(.075,.034,.018),float3(.190,.090,.042),fine),old);',
                'float3 q=p*70.; float e=.3, at=f.n(q); d=-(float3(f.n(q+float3(e,0,0)),f.n(q+float3(0,e,0)),f.n(q+float3(0,0,e)))-at)/e*.30;\n',
                skin + 'return lerp(.34,.82,old);', {}, metal=skin + 'return 1.-.9*old;', spec=.5)


def rags():
    skin = 'float worn=f.fbm(p*9.+own*7.), thread=f.n(p*float3(420.,420.,40.))*.5+f.n(p*float3(60.,60.,520.))*.5;\n'
    return body('M_FoeCloth', skin + """
float3 c=lerp(float3(.050,.048,.056),float3(.165,.150,.132),smoothstep(.34,.70,worn))*(.62+.76*thread);
c=lerp(c,float3(.034,.030,.022),smoothstep(.55,.15,p.z)*.8);
return c*lerp(.35,1.,sky);""", 'float3 q=p*float3(46.,46.,12.); float e=.3, at=f.n(q); d=-(float3(f.n(q+float3(e,0,0)),f.n(q+float3(0,e,0)),f.n(q+float3(0,0,e)))-at)/e*.35;\n',
                skin + 'return .86-.25*smoothstep(.55,.2,p.z);', {}, two_sided=True, spec=.2)


def core(gone=False):
    """The light in the chest, and behind the face. B.y: 1 in its middle, 0 at the ends of its veins."""
    if not gone:
        core(True)
    m = b.new_material('M_FoeCoreGone' if gone else 'M_FoeCore', unlit=True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    pins = {key: node(m, 'TextureCoordinate', coordinate_index=i) for i, key in enumerate('AB')}
    for name, value in (('Glow', .6), ('Violet', 0.)):
        pins[name] = node(m, 'ScalarParameter', parameter_name=name, default_value=value)
    pins.update(T=node(m, 'Time'), N=node(m, 'VertexNormalWS'), V=node(m, 'CameraVectorWS'))
    light = (custom(m, NOISE + """
float3 p=float3(A.x,A.y,B.x);
float mid=saturate(B.y), run=f.fbm(p*34.+float3(0,0,-T*.55)), face=saturate(dot(normalize(N),V));
float3 cold=lerp(float3(.035,.28,.80),float3(.24,.10,.85),Violet), hot=lerp(float3(.62,.94,1.),float3(.86,.74,1.),Violet);
float e=(.12+1.15*mid*mid)*lerp(.45,1.45,smoothstep(.30,.68,run));
return (cold*e*1.6+hot*pow(mid,3.)*pow(face,1.5)*1.7)*Glow*1.9;""", pins))
    if gone:
        going(m, light)
    else:
        out(light, 'MP_EMISSIVE_COLOR')
    return finish(m)


def blade():
    """The visitor's sword. uv: across from -1 to 1, along from 0 to 1."""
    m = b.new_material('M_Blade')
    m.set_editor_property('used_with_skeletal_mesh', True)
    pins = {'U': node(m, 'TextureCoordinate')}
    code = NOISE + 'float x=abs(U.x), drawn=f.n(float3(U.x*26.,U.y*5.,1.))*.5+f.n(float3(U.x*70.,U.y*13.,4.))*.5, spot=f.fbm(float3(U.x*2.6,U.y*26.,7.)), rim=smoothstep(.70,.96,x), groove=smoothstep(.30,.18,x)*smoothstep(.80,.62,U.y);\n'
    out(custom(m, code + 'return lerp(float3(.34,.36,.40),float3(.62,.65,.70),drawn)*lerp(1.,.52,groove)*lerp(1.,.55,smoothstep(.55,.72,spot))+.18*rim;', pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return lerp(.30,.46,drawn)+.22*smoothstep(.52,.74,spot)-.10*rim;', pins, scalar=True), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=1.), 'MP_METALLIC')
    return finish(m)


def cleaver():
    """The Wakecleaver (cleaver_mesh.py): dark stone, ground bright along its edge, small stars in it and one vein of the river. uv.x: -1 back, 1 edge, 3 what one holds; uv.y along it."""
    m = b.new_material('M_Cleaver')
    m.set_editor_property('used_with_skeletal_mesh', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'T': node(m, 'Time')}
    code = NOISE + 'float held=step(2.,U.x), x=U.x; float2 at=float2(x*4.6,U.y*112.); float big=f.fbm(float3(at*.16,3.)), small=f.fbm(float3(at*.9,8.)), rim=smoothstep(.78,.96,x)*(1-held);\n'
    out(custom(m, code + 'float3 stone=lerp(float3(.008,.011,.020),float3(.030,.038,.058),saturate(big*.7+small*.6-.15)); float3 grip=lerp(float3(.020,.012,.008),float3(.060,.036,.022),small);'
                         'return lerp(lerp(stone,float3(.42,.47,.52),rim*(.65+.35*small)),grip,held);', pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return lerp(lerp(.84-.18*big,.34,rim),.70,held);', pins, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + 'return rim*.9;', pins, scalar=True), 'MP_METALLIC')
    out(custom(m, code + 'return lerp(.16,.5,rim);', pins, scalar=True), 'MP_SPECULAR')  # else the lamp over the shoulder makes pale iron of it
    out(custom(m, code + 'float2 c=floor(at*float2(2.2,.9)), g=frac(at*float2(2.2,.9))-.5; float h=frac(sin(dot(c,float2(127.1,311.7)))*43758.5453), o=frac(h*91.7);'
                         'float star=step(.90,h)*exp(-dot((g-.5*float2(o-.5,frac(h*37.)-.5))*float2(1.,2.4),(g-.5*float2(o-.5,frac(h*37.)-.5))*float2(1.,2.4))*90.)*(.6+.4*sin(T*(1.+2.*o)+40.*h));'
                         'float vein=exp(-pow((x+.14)/.035,2.))*smoothstep(.03,.12,U.y)*smoothstep(1.,.80,U.y)*(.55+.45*f.n(float3(U.y*16.-T*.55,1.,2.)));'
                         'return (1-held)*(1-rim)*(star*float3(.55,.80,1.)*2.4+vein*float3(.08,.60,1.)*6.);', pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


# ---------------------------------------------------------------- what flies
def blood(name):
    """A picture of blood_art.py as a texture; brought in again only if it was painted anew."""
    path, home = '%sSourceAssets/generated/blood/%s.tga' % (burns.ROOT, name), HOME + '/Materials'
    with open(path, 'rb') as f:
        digest = hashlib.md5(f.read()).hexdigest()
    t = ue.load_asset(home + '/' + name) if b.assets.does_asset_exist(home + '/' + name) else None
    if t and b.assets.get_metadata_tag(t, 'source_md5') == digest:
        return t
    job = ue.AssetImportTask()
    for k_, v in dict(filename=path, destination_path=home, destination_name=name, automated=True, replace_existing=True, save=False, async_=False).items():
        job.set_editor_property(k_, v)
    b.tools.import_asset_tasks([job])
    t = ue.load_asset(home + '/' + name)
    for k_, v in dict(srgb=False, compression_settings=ue.TextureCompressionSettings.TC_BC7, virtual_texture_streaming=False, never_stream=True,
                      address_x=ue.TextureAddress.TA_CLAMP, address_y=ue.TextureAddress.TA_CLAMP).items():
        t.set_editor_property(k_, v)
    b.assets.set_metadata_tag(t, 'source_md5', digest)
    b.assets.save_loaded_asset(t, False)
    return t


def masks(m, n, color, alpha):
    """The four numbers of a node: the first three to one pin of the material, the last to another."""
    for pin, on in ((color, dict(r=True, g=True, b=True, a=False)), (alpha, dict(r=False, g=False, b=False, a=True))):
        part = node(m, 'ComponentMask', **on)
        if not b.mel.connect_material_expressions(n, '', part, ''):
            raise RuntimeError('cannot connect a mask')
        out(part, pin)


def bits():
    for name, code, sharp in (('M_BitSpark', 'return float3(15.,6.2,1.7)*f*1.6;', 1.6), ('M_BitMote', 'return float3(.9,3.6,6.4)*f*1.3;', 2.6),
                              ('M_BitGold', 'return float3(9.6,5.0,1.05)*f*1.5;', 2.0), ('M_BitStar', 'return float3(1.1,1.5,6.0)*f*smoothstep(60.,320.,PD);', 2.6)):
        m = b.new_material(name, unlit=True)
        s.soft_spark(m, code, {'PD': node(m, 'PixelDepth')} if name == 'M_BitStar' else {}, sharp)
        finish(m)
    for name, color, rough in (('M_BitMud', (.040, .032, .025), .42), ('M_BitDrop', (.36, .46, .56), .12)):
        m = b.new_material(name)
        m.set_editor_property('used_with_instanced_static_meshes', True)
        out(node(m, 'Constant3Vector', constant=ue.LinearColor(*color, 1)), 'MP_BASE_COLOR')
        out(node(m, 'Constant', r=rough), 'MP_ROUGHNESS')
        finish(m)

    # Blood: wet and dark, with a little light of its own, or in the blue of the cavern it would be black
    m = b.new_material('M_BitBlood')
    m.set_editor_property('used_with_instanced_static_meshes', True)
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(.16, .0025, .002, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.16), 'MP_ROUGHNESS')
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(.013, .0001, .0001, 1)), 'MP_EMISSIVE_COLOR')
    finish(m)

    # A jet of it (blood_art.py, SiofraBits.cpp). uv: along it and across; the points say how late it is (red), which picture (green), how much haze (blue).
    # It tears where it is thin; where it is thick no light comes through
    jet, soft = b.new_material('M_BloodJet', unlit=True, two_sided=True), blood('T_BloodJet')
    jet.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    n = custom(jet, """
float row=floor(I.g*3.+.5), late=I.r; float2 q=float2(U.x,(row+clamp(U.y,.012,.988))*.25);
float4 t=Texture2DSample(A,ASampler,q);
float up=Texture2DSample(A,ASampler,q-float2(0.,.0028)).g-Texture2DSample(A,ASampler,q+float2(0.,.0028)).g, on=Texture2DSample(A,ASampler,q+float2(.0024,0.)).g-t.g;
float a=smoothstep(late,late+max(.07,fwidth(t.r)*1.4),t.r), veil=saturate(t.b*I.b*(1.-late));
float shine=pow(saturate(abs(up)*2.6+on*1.3),2.);
float3 c=lerp(float3(.165,.0060,.0068),float3(.036,.0009,.0013),pow(saturate(t.g*1.15),.8))+shine*float3(.170,.058,.054);
float all=1.-(1.-a)*(1.-veil);
return float4((c*a+float3(.052,.0020,.0026)*veil*(1.-a))/max(all,.001),all*saturate((SD-PD)/3.));""", {'U': node(jet, 'TextureCoordinate'), 'I': node(jet, 'VertexColor'), 'A': node(jet, 'TextureObject', texture=soft, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
                                                                                                    'SD': node(jet, 'SceneDepth'), 'PD': node(jet, 'PixelDepth')})
    n.set_editor_property('output_type', ue.CustomMaterialOutputType.CMOT_FLOAT4)
    masks(jet, n, 'MP_EMISSIVE_COLOR', 'MP_OPACITY')
    finish(jet)

    # Where it has come down: wet, soaked in at the rim, and gone after a while, the thin places first. Which: 0 to 3
    m = b.new_material('M_BloodStain')
    m.set_editor_property('material_domain', ue.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    n = custom(m, """
float2 q=(clamp(U.xy,.004,.996)+float2(fmod(W,2.),floor(W*.5)))*.5; float4 t=Texture2DSample(A,ASampler,q);
float late=lerp(1.,.24,F), a=smoothstep(late,late+max(.16,fwidth(t.r)),t.r);
return float4(lerp(float3(.120,.0045,.0040),float3(.034,.0011,.0011),saturate(t.g*1.2)),a*.94);""", {'U': node(m, 'TextureCoordinate'), 'W': node(m, 'ScalarParameter', parameter_name='Which', default_value=0.),
                                                                                                'F': node(m, 'DecalLifetimeOpacity'), 'A': node(m, 'TextureObject', texture=blood('T_BloodStain'), sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)})
    n.set_editor_property('output_type', ue.CustomMaterialOutputType.CMOT_FLOAT4)
    masks(m, n, 'MP_BASE_COLOR', 'MP_OPACITY')
    out(node(m, 'Constant', r=.17), 'MP_ROUGHNESS')
    finish(m)

    trail = b.new_material('M_Trail', unlit=True, two_sided=True)  # uv: along the stroke, from the hilt (0) to the point (1)
    trail.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    out(custom(trail, NOISE + """
float y=saturate(U.y), torn=f.fbm(float3(U.x*5.,y*17.,T*3.)), line_=f.n(float3(U.x*1.5,y*46.,3.));    // a breath of light with threads in it, and one bright line where the point went
return I.rgb*I.a*(.085*pow(y,2.)*smoothstep(.35,.70,torn)+.13*pow(y,4.)*line_*line_+.20*exp(-pow((y-.965)*58.,2.)))*smoothstep(0.,.35,U.x);""", {'U': node(trail, 'TextureCoordinate'), 'I': rgba(trail), 'T': node(trail, 'Time')}), 'MP_EMISSIVE_COLOR')
    finish(trail)

    bolt = b.new_material('M_Bolt', unlit=True)
    s.soft_spark(bolt, 'return float3(1.3,4.6,8.)*(f*2.2+.10);', {}, 2.2)
    finish(bolt)


def rgba(m):
    """The colour of the points with its alpha."""
    v = node(m, 'VertexColor')
    n = node(m, 'AppendVector')
    b.mel.connect_material_expressions(v, '', n, 'A')
    b.mel.connect_material_expressions(v, 'A', n, 'B')
    return n


# ---------------------------------------------------------------- wood, roots, reeds
def wood():
    """Planks. uv: metres along the grain and across it, every plank somewhere else."""
    m = b.new_material('M_OldWood', two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'N': node(m, 'VertexNormalWS')}
    code = NOISE + """
float2 u=U.xy; float whole=f.n(float3(floor(u.x*.0+u.y*7.),3.,1.));
float warp=f.fbm(float3(u.x*1.7,u.y*6.,2.));
float ring=f.n(float3(u.x*2.6+warp*2.,u.y*95.+warp*9.,5.))*.6+f.n(float3(u.x*9.,u.y*310.,8.))*.4;
float crack=smoothstep(.30,.16,f.n(float3(u.x*1.4,u.y*34.+warp*5.,11.)))*smoothstep(.35,.6,f.n(float3(u.x*3.,u.y*8.,14.)));
float wet=smoothstep(95.,10.,P.z+40.*(warp-.5)), green=smoothstep(.45,.75,warp+.35*N.z-.15+.4*smoothstep(160.,20.,P.z));
"""
    out(custom(m, code + """
float3 c=lerp(float3(.040,.029,.022),float3(.205,.176,.146),smoothstep(.20,.85,ring));
c=lerp(c,dot(c,float3(.3,.59,.11))*float3(.92,1.,1.08),.45)*lerp(.70,1.15,warp);        // the river has washed the brown out of it
c*=1.-.86*crack;
c=lerp(c,float3(.034,.050,.030)*(.5+1.4*ring),green*.70);
return c*lerp(1.,.42,wet);""", pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return lerp(lerp(.86,.72,ring),.30,wet);', pins, scalar=True), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.35), 'MP_SPECULAR')
    out(custom(m, NOISE + """
float2 u=U.xy; float warp=f.fbm(float3(u.x*1.7,u.y*6.,2.)); float e=.0016;
float a=f.n(float3(u.x*2.6+warp*2.,u.y*95.+warp*9.,5.)), c=f.n(float3(u.x*2.6+warp*2.,(u.y+e)*95.+warp*9.,5.));
float a2=f.n(float3(u.x*1.4,u.y*34.+warp*5.,11.)), c2=f.n(float3(u.x*1.4,(u.y+e)*34.+warp*5.,11.));
return normalize(float3(0.,-(c-a)*2.4-(c2-a2)*2.8,1.));""", {'U': pins['U']}), 'MP_NORMAL')
    return finish(m)


def bark(title='M_Root', vein=1., skeletal=False):
    """Roots. uv: metres along them and round them."""
    m = b.new_material(title, two_sided=True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'N': node(m, 'VertexNormalWS'), 'T': node(m, 'Time')}
    # Bark has torn into long ridges with clefts between them that close and open again. Threads alone look like running water, and even plates look like the hide of a giraffe
    noisy = NOISE + """
struct B {
  float2 o(float2 g){ return frac(sin(float2(dot(g,float2(127.1,311.7)),dot(g,float2(269.5,183.3))))*43758.5453); }
  float plate(float2 u,float turn){
    float2 s=float2(sin(u.x*7.3+u.y*31.)+.6*sin(u.x*17.9-u.y*43.),sin(u.x*11.7+u.y*19.)+.6*sin(u.x*27.1+u.y*57.));
    float2 q=float2(u.x*.95+turn*1.4+s.x*.045,u.y*10.5+turn*3.4+s.y*.13), i=floor(q); float a=9.,c=9.;
    for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++){ float2 g=i+float2(x,y); float d=length(g+.05+.9*o(g)-q); if(d<a){c=a;a=d;} else c=min(c,d); }
    float open=saturate(.5+.38*sin(u.x*2.1+turn*11.)+.3*sin(u.y*13.+u.x*1.3));      // how far the cleft is torn here
    return lerp(1.,smoothstep(0.,.50,c-a),.30+.70*open);
  }
} bark;
"""
    code = noisy + """
float2 u=U.xy; float big=f.fbm(P/170.), turn=f.fbm(float3(u.x*.9,u.y*2.2,3.));
float ridge=bark.plate(u,turn), fine=f.n(float3(u.x*21.,u.y*46.+turn*12.,8.))*.6+f.n(float3(u.x*55.,u.y*80.,2.))*.4;
float line_=ridge*(.55+.45*fine);
"""
    out(custom(m, code + """
float3 c=lerp(float3(.020,.016,.015),float3(.190,.158,.132),smoothstep(.18,.92,line_))*lerp(.55,1.2,big);
c=lerp(c,dot(c,float3(.3,.59,.11))*float3(.86,.98,1.12),.35);
float moss=smoothstep(.52,.86,N.z*.55+big*.7+.18*fine);
return lerp(c,float3(.028,.052,.036)*(.35+1.7*fine),moss*.85);""", pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return lerp(.44,.82,line_);', pins, scalar=True), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.4), 'MP_SPECULAR')
    if vein:
        out(custom(m, code + """
float way=f.fbm(float3(u.x*.55,u.y*1.6+turn,17.)), thread=(exp(-pow((way-.5)*150.,2.))+.10*exp(-pow((way-.5)*38.,2.)))*smoothstep(.44,.62,f.fbm(P/190.+4.))*lerp(.25,1.,fine);
return float3(.010,.098,.160)*thread*(.45+.55*sin(u.x*2.4-T*.9+big*9.))*%f;""" % vein, pins), 'MP_EMISSIVE_COLOR')
    out(custom(m, noisy + """
float2 u=U.xy; float turn=f.fbm(float3(u.x*.9,u.y*2.2,3.)); float2 e=float2(.012,.006);
float a=bark.plate(u,turn), c=bark.plate(u+float2(0.,e.y),turn), d=bark.plate(u+float2(e.x,0.),turn);
float a2=f.n(float3(u.x*21.,u.y*46.+turn*12.,8.)), c2=f.n(float3(u.x*21.,(u.y+e.y)*46.+turn*12.,8.)), d2=f.n(float3((u.x+e.x)*21.,u.y*46.+turn*12.,8.));
return normalize(float3(-(d-a)*1.1-(d2-a2)*.9,-(c-a)*1.3-(c2-a2)*1.0,1.));""", {'U': pins['U']}), 'MP_NORMAL')
    return finish(m)


SWAY = """
float up=U.x>1.5?1.:U.x, a=U.y*6.283;
float gust=.55+.45*sin(P.x*.0021+P.y*.0013-T*.62)*sin(P.x*.0009-P.y*.0017+T*.31);
return float3(sin(T*1.15+P.x*.011+a)+1.2*gust,cos(T*.93+P.y*.013+a*1.7)*.7+.5*gust,-.10*gust)*up*up*%f;"""


# Whoever walks through them parts them, and between the eye and the visitor they lie down
YIELD = """
float up=U.x>1.5?1.:U.x;
float2 off=O.xy-W.xy; float d=max(length(off),1.);
float near_=smoothstep(105.,30.,d)*step(abs(O.z-W.z),260.);
float2 ab=W.xy-C.xy; float t=saturate(dot(O.xy-C.xy,ab)/max(dot(ab,ab),1.)), e=length(O.xy-C.xy-ab*t);
float low=smoothstep(130.,70.,e)*step(length(ab),1500.)*step(abs(O.z-C.z),500.);
low=max(low,smoothstep(290.,170.,length(O.xy-C.xy))*step(abs(O.z-C.z),500.));      // right before the lens an ear is a heap of large triangles
float down=max(near_*.42,low*.84);
return S*(1.-down)+float3(off/d*near_*62.*up*up,-(P.z-O.z)*down);"""


def walker():
    """Where the visitor stands: SiofraJourney.cpp writes it down in every frame."""
    path = HOME + '/Materials/MPC_Walker'
    c = ue.load_asset(path) if ue.EditorAssetLibrary.does_asset_exist(path) else ue.AssetToolsHelpers.get_asset_tools().create_asset(
        'MPC_Walker', HOME + '/Materials', ue.MaterialParameterCollection, ue.MaterialParameterCollectionFactoryNew())
    if not c.get_editor_property('vector_parameters'):
        one = ue.CollectionVectorParameter()
        one.set_editor_property('parameter_name', 'Visitor')
        one.set_editor_property('default_value', ue.LinearColor(0, 0, -1.e6, 1))
        c.set_editor_property('vector_parameters', [one])
        ue.EditorAssetLibrary.save_loaded_asset(c)
    return c


REEDS = """
float plume=step(1.5,U.x), up=plume>0.?1.:U.x;
float3 c=lerp(float3(.012,.018,.017),lerp(float3(.058,.082,.060),float3(.150,.138,.092),frac(U.y*5.3+I)),pow(up,1.3));
c=lerp(c,lerp(float3(.165,.140,.150),float3(.260,.225,.200),U.y),plume);
return c*lerp(.7,1.2,frac(I*7.7+U.y));"""


def reed(title='M_Reed', color=REEDS, sway=9.):
    """uv: how far up, and a number of its own; the plumes have 2 added to the first."""
    m = b.new_material(title, two_sided=True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'I': node(m, 'PerInstanceRandom'), 'P': node(m, 'WorldPosition')}
    col = custom(m, color, pins)
    out(col, 'MP_BASE_COLOR')
    out(custom(m, 'return C*float3(.55,.75,.85);', {'C': col}), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.62), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.25), 'MP_SPECULAR')
    pivot = node(m, 'TransformPosition', transform_source_type=ue.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=ue.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    ue.MaterialEditingLibrary.connect_material_expressions(node(m, 'Constant3Vector', constant=ue.LinearColor(0, 0, 0, 1)), '', pivot, '')
    out(custom(m, YIELD, {'S': custom(m, SWAY % sway, {'U': pins['U'], 'T': node(m, 'Time'), 'P': node(m, 'WorldPosition')}), 'U': pins['U'], 'P': node(m, 'WorldPosition'), 'O': pivot,
                          'C': node(m, 'CameraPositionWS'), 'W': node(m, 'CollectionParameter', collection=walker(), parameter_name='Visitor')}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def shroom():
    m = b.new_material('M_Shroom', two_sided=True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'I': node(m, 'PerInstanceRandom'), 'T': node(m, 'Time'), 'N': node(m, 'VertexNormalWS'), 'P': node(m, 'WorldPosition')}
    # A skin with blotches and pale warts, dirty at the foot; the light sits under the cap and in its rim, the top is only skin
    skin = NOISE + 'float blot=f.fbm(P/4.3), fine=f.n(P*1.9), wart=smoothstep(.70,.80,f.n(P/1.7+9.))*step(.02,U.x)*step(0.,N.z);\n'
    out(custom(m, skin + """
float3 c=lerp(float3(.060,.050,.046),float3(.215,.190,.165),smoothstep(.25,.75,blot)), stem=lerp(float3(.070,.060,.052),float3(.260,.240,.210),blot*.7+fine*.3);
c=lerp(c,float3(.050,.105,.120),saturate(U.x*1.2-.1)*.7); c=lerp(c,float3(.34,.33,.30),wart*.8);
return lerp(stem,c,step(.02,U.x))*lerp(.65,1.15,fine);""", pins), 'MP_BASE_COLOR')
    out(custom(m, skin + 'return lerp(.38,.78,blot*.6+fine*.4);', pins, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, skin + """
float k=saturate(U.x*1.25-.25), breath=.75+.25*sin(T*(.6+.5*U.y)+U.y*40.+I*20.);
return lerp(float3(.008,.150,.225),float3(.080,.060,.300),smoothstep(.72,.95,frac(U.y*3.1+I)))*(.05+1.15*k*k)*lerp(.35,1.25,blot)*breath*lerp(1.7,.30,smoothstep(-.3,.6,N.z))*step(.01,U.x);""", pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


# ---------------------------------------------------------------- lamps and mist
def much(m):
    """How far a lamp burns: the number its flame carries itself (SiofraKeeper.cpp)."""
    return node(m, 'ScalarParameter', parameter_name='Much', default_value=1., use_custom_primitive_data=True, primitive_data_index=0)


LAMP = ((-7., 6., 6., 96., 100., 0., 1, .78), (13., -11., 4., 74., 74., .41, -2, .95), (-15., -14., 4., 66., 62., .73, 2, .85))
GOLD = """k*=smoothstep(0.,.05,up)*saturate((Lit*1.35-up)*5.);
  float3 glow=lerp(float3(.42,.040,.004),float3(1.,.200,.026),smoothstep(.10,.55,a.g)); glow=lerp(glow,float3(1.,.56,.17),smoothstep(.50,1.,a.g));
  c=glow*a.r*(.32+1.45*a.a)*2.7;"""


def flame():
    """Warm: in this land all that wants to kill is cold blue, and whoever sees gold far off knows that they may rest there."""
    return burns.fire('M_LampFlame', ('T_FlameA', 'T_FlameB'), FLAME, LAMP, GOLD, 27., 9., .55, much)


def pyre():
    """The sword in the stone and the wood round it (pyre_sword() in realm_props.py). While it burns the blade is hot where the fire is, and embers glow in the clefts of the wood."""
    m = b.new_material('M_PyreSword')
    pins = {'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'O': node(m, 'ObjectPositionWS'), 'T': node(m, 'Time'), 'Lit': much(m)}
    code = NOISE + """
float3 p=P-O; float bronze=step(2.,U.x)*step(U.x,4.), grip=step(4.,U.x)*step(U.x,6.), wood=step(6.,U.x), steel=step(U.x,1.5);
float x=abs(U.x), drawn=f.n(float3(U.x*24.,U.y*6.,1.))*.5+f.n(float3(U.x*66.,U.y*15.,4.))*.5, spot=f.fbm(p*.23), fine=f.n(p*1.7);
float old=smoothstep(.44,.66,spot+.18*(fine-.5)+.10*smoothstep(.55,.1,U.y)), groove=steel*smoothstep(.32,.20,x), rim=steel*smoothstep(.74,.98,x);
float cleft=smoothstep(.40,.22,f.n(p*float3(.75,.75,.75)+f.fbm(p*.2)*3.));
"""
    out(custom(m, code + """
float3 iron=lerp(float3(.40,.42,.45)*(.7+.5*drawn),lerp(float3(.070,.040,.026),float3(.165,.092,.052),fine),old)*lerp(1.,.5,groove)+.16*rim*(1.-old);
float3 br=lerp(float3(.36,.235,.105)*(.65+.6*fine),float3(.070,.150,.128)*(.6+.9*fine),smoothstep(.46,.64,spot));
float3 gr=float3(.060,.040,.030)*(.6+.9*fine), wo=lerp(float3(.105,.082,.066),float3(.014,.012,.012),smoothstep(.12,.24,U.y+.10*(spot-.5)))*(.6+.8*fine)*lerp(1.,.35,cleft);
return iron*steel+br*bronze+gr*grip+wo*wood;""", pins), 'MP_BASE_COLOR')
    out(custom(m, code + 'return steel*lerp(.30,.80,old)+bronze*lerp(.34,.74,smoothstep(.46,.64,spot))+grip*.66+wood*.86;', pins, scalar=True), 'MP_ROUGHNESS')
    out(custom(m, code + 'return steel*(1.-.9*old)+bronze*(1.-.8*smoothstep(.46,.64,spot));', pins, scalar=True), 'MP_METALLIC')
    out(custom(m, code + """
float beat=.75+.25*sin(T*2.1+spot*23.), hot=steel*smoothstep(.62,.16,U.y+.12*(spot-.5));
return (float3(1.,.115,.012)*hot*hot*1.5+float3(1.,.17,.018)*wood*cleft*smoothstep(.10,.26,U.y)*2.6)*beat*Lit*Lit;""", pins), 'MP_EMISSIVE_COLOR')
    finish(m)

    # Fire that winds up round the blade: it runs along its ribbon and tears at its rims
    m = b.new_material('M_PyreCoil', unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ALPHA_COMPOSITE)
    m.set_editor_property('use_translucency_vertex_fog', False)
    pins = {'U': node(m, 'TextureCoordinate'), 'O': node(m, 'ObjectPositionWS'), 'T': node(m, 'Time'), 'Lit': much(m), 'N': node(m, 'VertexNormalWS'), 'V': node(m, 'CameraVectorWS')}
    code = NOISE + """
float which=step(1.5,U.x), u=U.x-2.*which, y=U.y*2.-1., own=which*7.3+dot(O.xy,float2(.0137,.0071));
float a=f.fbm(float3(u*4.2-T*1.1,y*.9-T*.5,own+T*.35)), c=f.fbm(float3(u*13.-T*2.6,y*2.1-T*1.1,own+T*.8));
float body=1.-abs(y+(a-.5)*1.3)-1.15*c, k=smoothstep(-.02,.62,body)*smoothstep(.03,.22,u)*smoothstep(1.,.45,u+.7*(a-.4))*saturate((Lit*1.35-u)*4.);
k*=smoothstep(.05,.60,abs(dot(normalize(N),V)));                                  // seen from its edge a ribbon would be a wire
"""
    out(custom(m, code + 'float3 glow=lerp(float3(.50,.040,.004),float3(1.,.20,.024),smoothstep(.10,.6,k)); glow=lerp(glow,float3(1.,.50,.14),smoothstep(.60,1.,k)); return glow*k*1.7;', pins), 'MP_EMISSIVE_COLOR')
    out(custom(m, code + 'return k*.30;', pins, scalar=True), 'MP_OPACITY')
    return finish(m)


def shard():
    m = b.new_material('M_Shard')
    m.set_editor_property('used_with_nanite', False)
    pins = {'U': node(m, 'TextureCoordinate'), 'T': node(m, 'Time'), 'N': node(m, 'VertexNormalWS'), 'V': node(m, 'CameraVectorWS')}
    out(node(m, 'Constant3Vector', constant=ue.LinearColor(.34, .38, .40, 1)), 'MP_BASE_COLOR')
    out(node(m, 'Constant', r=.35), 'MP_ROUGHNESS')
    out(custom(m, NOISE + """
float rim=pow(1.-saturate(dot(normalize(N),V)),2.), run=f.fbm(float3(U.x*30.,U.y*30.,T*.4));
return float3(.10,.52,.95)*(.30+1.9*rim+1.1*smoothstep(.45,.7,run))*(.85+.15*sin(T*1.7));""", pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


def mist():
    """An even pale golden pane in the doorway to the disc (disc_gate() in realm_city.py), with mist moving in it. uv: across from -1 to 1 at the stone, and metres above the ground.
    Thin veils rise in it, one behind the other; what lies deeper shifts against what lies nearer as one walks past, as behind glass. All of them have nearly the same gold: with
    dark patches it looked like a hide."""
    m = b.new_material('M_MistWall', unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('use_translucency_vertex_fog', False)
    pins = {'U': node(m, 'TextureCoordinate'), 'T': node(m, 'Time'), 'SD': node(m, 'SceneDepth'), 'PD': node(m, 'PixelDepth'),
            'Left': node(m, 'ScalarParameter', parameter_name='Left', default_value=1.), 'V': node(m, 'CameraVectorWS'), 'N': node(m, 'VertexNormalWS')}
    code = NOISE + """
float3 v=normalize(V), n_=normalize(N); n_*=sign(dot(n_,v)+1e-5); float3 side=normalize(cross(float3(0.,0.,1.),n_)); float face=max(dot(v,n_),.22);
float2 slip=-float2(dot(v,side),v.z)/face, at=float2(U.x*3.,U.y); float veil=0., wisp=0.;
for(int i=0;i<4;i++){
  float2 u=at+slip*(.06+.30*i); float w=f.fbm(float3(u.x*.42,u.y*.26-T*.045,i*7.+T*.04));
  float n=f.fbm(float3(u.x*1.15+w*2.6,u.y*.42+w*1.5-T*.13,i*3.7+T*.05));          // taller than wide, like curtains
  veil+=.25*smoothstep(.20,.80,n); wisp+=.25*pow(saturate(1.-abs(n-.52)*4.5),3.);
}
float edge=smoothstep(.62,1.,abs(U.x)), low=exp(-max(U.y,0.)*.55);
float eaten=(f.fbm(float3(at.x*1.1,at.y*.9,21.))-.18)*1.55, left_=smoothstep(0.,.16,Left*1.14-eaten)*saturate(Left*8.), burn=left_*(1.-left_)*4.*step(Left,.985);
float rim=pow(1.-saturate(dot(v,n_)),3.), foot=exp(-max(SD-PD,0.)/16.);
"""
    out(custom(m, code + 'return lerp(float3(.018,.0105,.0050),float3(.108,.064,.028),smoothstep(.12,.88,veil))*(.75+.55*low)+float3(1.,.64,.26)*(.055*wisp+.040*edge*(.3+veil)+.015*rim+.06*foot+1.1*burn);', pins), 'MP_EMISSIVE_COLOR')
    out(custom(m, code + 'return saturate(.42+.40*smoothstep(.15,.85,veil)+.16*low+.10*edge)*left_*saturate((PD-14.)/40.);', pins, scalar=True), 'MP_OPACITY')
    return finish(m)


def quake():
    """What runs outwards when a great one stamps (ASiofraOmen::Draw()): starlight out of the joints of the floor. uv: the angle round its middle; -1 to 0 over the floor behind it, the
    longer ago the further down, 0 to 1 up. Points: red, how much of it is left; green, which of its three curtains. It only adds light: with a skin of its own it was a fence of glass.
    The joints belong to the floor, not to the wave: they stay where they are, flare up when it passes and cool down from white over blue to violet."""
    m = b.new_material('M_Quake', unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('use_translucency_vertex_fog', False)
    pins = {'U': node(m, 'TextureCoordinate'), 'T': node(m, 'Time'), 'I': node(m, 'VertexColor'), 'PD': node(m, 'PixelDepth'),
            'V': node(m, 'CameraVectorWS'), 'N': node(m, 'VertexNormalWS'), 'P': node(m, 'WorldPosition')}
    out(custom(m, NOISE + """
float near_=smoothstep(30.,170.,PD);
if(U.y<0.){
  float back=saturate(-U.y);
  float2 g=P.xy/118.+.55*(float2(f.fbm(float3(P.xy/95.,3.)),f.fbm(float3(P.xy/95.,17.)))-.5), c=floor(g); float one=9., two=9.;
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++){ float2 o=c+float2(i,j); float d=length(o+float2(f.h(float3(o,1.)),f.h(float3(o,2.)))-g); if(d<one){ two=one; one=d; } else two=min(two,d); }
  float edge=two-one, own=f.fbm(float3(P.xy/160.,T*.35)), heat=pow(1.-back,1.7)*saturate(.25+1.5*own);
  float broken=smoothstep(.36,.62,f.fbm(float3(P.xy/74.,41.))), joint=exp(-edge*lerp(44.,90.,back))*(.06+.94*broken), glow=exp(-edge*6.)*.05, flash=exp(-back*16.);
  float3 hue=lerp(float3(.75,.95,1.15),float3(.14,.40,1.25),smoothstep(0.,.22,back)); hue=lerp(hue,float3(.34,.12,.95),smoothstep(.25,.85,back));
  float foam=pow(saturate(1.-abs(f.fbm(float3(P.xy/46.+own*2.5,T*.9))-.5)*6.),2.)*exp(-back*4.5)*.42;  // on water: torn light that is soon gone
  joint=lerp(joint,foam,I.b);
  return hue*(joint*1.7+glow+flash*(.03+.34*own*own))*smoothstep(0.,.07,back)*heat*I.r*near_;
}
float seed=I.g*31., up=U.y; float2 ring=float2(cos(U.x),sin(U.x))*9.+seed;
float turned=smoothstep(.08,.80,abs(dot(normalize(V.xy+1e-5),normalize(N.xy+1e-5))));  // seen along itself every curtain is a wall
float w=f.fbm(float3(ring*1.1,up*1.3-T*1.5)), high=.20+1.0*smoothstep(.28,.72,f.fbm(float3(ring*.5,T*.9+seed)));
near_*=smoothstep(200.,760.,PD)*.85+.15;  // what runs at the lens itself must not hide the one who stamps
float v=f.fbm(float3(ring*1.9+5.,up*3.-T*2.2));
float a=f.fbm(float3(ring*1.7+w*2.6,up*2.6-T*3.1+v*1.5)), b_=f.fbm(float3(ring*4.2+v*5.,up*5.5-T*5.2+w*4.)), h=up/high;  // it curls: with its noise drawn out upwards it was hair
float body=a*.62+b_*.38, lick=smoothstep(0.,.30,body+.24-h*.72)*smoothstep(1.,.62,up);
float thread=pow(saturate(1.-abs(b_-.5)*5.),3.)*lick;                                    // fine bright threads where it tears
float foot=exp(-up*26.);
float3 hue=lerp(float3(.16,.46,1.10),float3(.05,.19,1.00),smoothstep(.03,.34,h)); hue=lerp(hue,float3(.30,.08,.90),smoothstep(.34,1.0,h));
return (hue*(lick*pow(body,3.)*1.5+thread*.75*(1.-.5*h))+float3(.34,.66,1.10)*foot*(.05+1.5*a*a))*I.r*turned*near_;""", pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


def tail():
    """One grain of the fine dust the lift loses (ASiofraKeeper::Trail()). uv: -1 to 1 from its middle; colour and alpha of the points: its light. Faint: no bloom round it."""
    m = b.new_material('M_LiftTail', unlit=True, two_sided=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    out(custom(m, 'float r=dot(U.xy,U.xy); return I.rgb*I.a*3.2*exp(-r*4.5)*smoothstep(1.,.5,r);', {'U': node(m, 'TextureCoordinate'), 'I': rgba(m)}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def plate():
    """The stone in the middle of the lift that one steps on: like the rest of it, but what is cut into it breathes in the colours of the sky, so that one sees it is alive."""
    return s.cleft_material('M_LiftPlate', (2.6, 1.05), mossy=0., bumps=.62, more=HEWN, scans=('mossy_rock', 'mossy_rock', 'brown_mud'), fine=.85, grit=(.015, .11), apart=True, rides=True,
                            shine='return lerp(float3(.05,.34,.80),float3(.34,.20,.95),.5+.5*sin(T*.9+U.y*60.))*smoothstep(.30,.95,U.x)*(1.1+.7*sin(T*2.1));')


def foes():
    """All that build_fight.py needs."""
    b.MATS = HOME + '/Materials'
    for make in (mud, stone, iron, rags, core, blade, cleaver, bits, flame, pyre, omen, quake, shard, mist, tail, plate):
        make()
    return things()


def things():
    b.MATS = HOME + '/Materials'
    return dict(OldWood=wood(), Root=bark(), RootDark=bark('M_RootGate', 2.2))


# Rock of three kinds in wide patches, darker where it lies flat, with moss on its shelves and a white bed of stone running through it now and then
PATCHES = """
float2 far_=float2(sin(P.x*.00031+1.3*sin(P.y*.00023+.7)),sin(P.y*.00027+1.1*sin(P.x*.00019+2.1)));
float kind=saturate(.5+.42*far_.x+.30*(G.r-.5)), other=saturate(.5+.42*far_.y+.30*(c-.3));
float3 hue=lerp(float3(.70,.86,1.06),float3(1.10,.88,.86),smoothstep(.35,.75,kind)); hue=lerp(hue,float3(.74,1.02,.92),.8*smoothstep(.55,.90,other));
col*=hue*lerp(.62,1.12,smoothstep(.22,.62,G.r));
float bed=sin(P.z*%s+far_.x*3.+G.r*3.2+(P.x-P.y)*.0011); col*=1.+.55*smoothstep(.88,.97,bed)*(1.-abs(N.z))-.28*smoothstep(-.80,-.95,bed);
col*=lerp(1.,%f,smoothstep(.25,.85,N.z));
col=lerp(col,float3(.022,.036,.024)*(.35+3.0*c),%f*smoothstep(.42,.86,N.z+(c-.2)*1.3)*smoothstep(.30,.60,G.r+.3*other));"""
# In the clefts of some of it something grows that has light of its own
GROWS = """
float2 far_=float2(sin(P.x*.00061+1.3*sin(P.y*.00043+.7)),sin(P.y*.00057+1.1*sin(P.x*.00039+2.1)));
float where=smoothstep(.30,.95,far_.x*.6+far_.y*.6+(G.r-.45)*2.2)*smoothstep(1500.,150.,P.z-900.*step(1200.,P.z));
return float3(.004,.105,.150)*where*smoothstep(.30,.05,c)*smoothstep(.55,.72,Q.r)*(1.-abs(N.z))*.9;"""


# Hewn stone. U.x: below zero the number of a block, above zero how deep a sign is cut there; U.y: metres above its foot (realm_props.py). Every block has a tone of its
# own, the grain is quieter than on bare rock, water has run down it, moss climbs up from its foot and sits on its top
HEWN = """
float own=U.x<-.0005?-U.x:.37, cut=saturate(U.x), up=U.y;
float2 wide_=float2(sin(P.x*.0011+1.7*sin(P.y*.0009)),sin(P.y*.0013+1.3*sin(P.x*.0007)));
float grain=lerp(.21,lerp(a,c,.55),.46);                                         // a quiet pale stone; what tells one from the next is its tone, not its cracks
col=grain*lerp(float3(.80,.85,.94),float3(1.05,.97,.87),saturate(.5+.30*wide_.x+.9*(G.r-.45)+.25*(own-.5)))*lerp(.92,1.06,frac(own*13.7))*lerp(.42,1.18,smoothstep(.20,.66,G.r))*1.02;  // hardly any step from stone to stone: a wall is one thing, stained as a whole
float crust=smoothstep(.50,.74,c*1.5+.55*(G.r-.4)+.25*N.z); col=lerp(col,float3(.34,.36,.35)*(.5+.9*a),.42*crust);  // pale lichen
col*=1.-.50*smoothstep(.44,.66,Q.r)*(1.-abs(N.z));
col=lerp(col,col*float3(1.22,.94,.70),.55*smoothstep(.55,.72,G.r+.18*wide_.y));
float low=saturate(1.-up/1.6)*saturate(1.3-1.6*N.z);                              // it climbs up a wall; a slab people walk on has it only in its joints
float green=smoothstep(.56,.92,N.z*.36+.55*low+(c-.2)*1.3+.75*(G.r-.45))*lerp(1.,.22,smoothstep(.62,.93,N.z));
col=lerp(col,float3(.040,.047,.032)*(.35+3.0*c),.74*green);
float flat_=smoothstep(.6,.95,N.z)*(1.-green), soil=smoothstep(.34,.66,c*.9+.8*(G.r-.45)+.35*(Q.r-.4)+.18);
col=lerp(col,lerp(col*.80,float3(.060,.056,.052)*(.5+1.6*c),.72*soil),flat_);     // on what lies flat people and rain have left earth; clean it shone like paper
col*=lerp(1.,.24,cut);"""
SIGNS = """
float2 wide_=float2(sin(P.x*.0023+1.7*sin(P.y*.0019)),sin(P.y*.0021+1.3*sin(P.x*.0017)));
float some=smoothstep(.05,.75,wide_.x*.6+wide_.y*.6+(G.r-.45)*1.8), breath=.60+.40*sin(T*.7+P.z*.012+wide_.x*5.);
return float3(.020,.170,.300)*smoothstep(.30,.95,U.x)*some*breath*smoothstep(7.,1.5,U.y)*1.25;"""
# The windows of the tower. U.x: how much of a window is there, U.y: a number of its own; behind some of them there is still light
WINDOWS = """
float lit=step(.52,frac(U.y*7.77)), way=frac(U.y*31.3);
float3 hue=lerp(float3(.16,.72,1.25),float3(.52,.40,1.30),step(.80,way));
return hue*smoothstep(.45,.95,U.x)*lit*lerp(.35,1.5,way)*(.80+.20*sin(T*.45+U.y*90.))*1.9;"""


# Mountains far off. U.x: how much water has run there, U.y: 0 in a gully, .5 on a plain slope, 1 on an edge (massif() in realm_mesh.py). Steep faces show their beds, bent and
# broken; what has come down lies pale in the gullies and at their feet; the edges are bare and catch the light; on the highest shoulders lies something like frost
FAR = """
float2 far_=float2(sin(P.x*.00031+1.3*sin(P.y*.00023+.7)),sin(P.y*.00027+1.1*sin(P.x*.00019+2.1)));
float run=saturate(U.x), edge=saturate(U.y*2.-1.), deep=saturate(1.-U.y*2.), steep=smoothstep(.86,.52,N.z);
float3 hue=lerp(float3(.72,.86,1.08),float3(1.08,.90,.92),smoothstep(.3,.8,.5+.42*far_.x+.5*(G.r-.5)));
col*=hue*lerp(.60,1.18,smoothstep(.22,.62,G.r));
float lie=P.z+(P.x*.21-P.y*.13)+900.*(G.r-.45)+260.*far_.y;
float beds=(.5+.5*sin(lie*.0105))*(.5+.5*sin(lie*.0043+2.*far_.x)), thin=.5+.5*sin(lie*.041+3.*c);
col*=1.+steep*(.75*smoothstep(.45,.9,beds)-.42*smoothstep(.22,.02,beds)+.22*(thin-.5));
float3 loose=float3(.150,.172,.205)*(.55+1.5*c);
col=lerp(col,loose,.80*smoothstep(.30,.75,run+(c-.2)*.8)*smoothstep(.50,.74,N.z));
col*=lerp(1.,.30,deep)*(1.+.85*edge);
col=lerp(col,float3(.30,.35,.43)*(.7+.9*c),.55*smoothstep(.70,.90,N.z+.35*(c-.2))*smoothstep(3200.,6200.,P.z+1600.*(G.r-.45)));
col*=.40;                                                                         // night: from the lift they stood there like ice, brighter than all that is near"""


def rocks():
    return dict(RealmRock=s.cleft_material('M_RealmRock', gain=.70, mossy=.7, more=PATCHES % ('.0125', .62, .70), shine=GROWS, fine=.62),
                RealmGround=s.ground_material('M_RealmGround', True),
                Gravel=gravel(),
                RealmFar=s.cleft_material('M_RealmFar', (47., 19.), gain=1.10, mossy=.2, bumps=1.35, more=FAR, fine=6.3),
                RealmTower=s.cleft_material('M_RealmTower', (9., 3.9), gain=1.05, mossy=0., more='col*=float3(.92,.95,1.08)*lerp(.60,1.25,smoothstep(.22,.66,G.r))*lerp(1.,.12,saturate(U.x));', shine=WINDOWS))


def kept(title='M_KeptStone', **more):
    """What people have hewn: steles, houses, lamps, slabs."""
    return s.cleft_material(title,(2.6, 1.05), mossy=0., bumps=.62, more=HEWN, shine=SIGNS, fine=.85, scans=('mossy_rock', 'mossy_rock', 'brown_mud'), grit=(.015, .11), apart=True, **more)


def omen():
    """The steles that come out of the ground (SiofraOmen.cpp): wet and dark, and what is cut into them burns coldly."""
    return s.cleft_material('M_OmenStone', (2.6, 1.05), gain=.50, mossy=0., bumps=.8, more=HEWN, scans=('mossy_rock', 'mossy_rock', 'brown_mud'), fine=.85, grit=(.015, .11), rides=True,
                            shine='return float3(.030,.300,.560)*smoothstep(.25,.85,U.x)*(1.5+.5*sin(T*6.+U.y*4.));')


# Stones as large as a fist, washed round. -U.x: a number of its own for each; U.y: how high it stands out of the ground
STONES = """
float own=saturate(-U.x);
float3 tone=lerp(float3(.62,.72,.86),float3(1.04,.94,.82),frac(own*5.13)); tone=lerp(tone,float3(1.30,1.30,1.26),step(.86,frac(own*9.7)));
col=(.10+.55*c+.35*a)*tone*lerp(.42,1.15,frac(own*13.9))*.62*lerp(.40,1.,smoothstep(-.005,.022,U.y));"""


def gravel():
    return s.cleft_material('M_Gravel', (.9, .34), mossy=0., bumps=.35, more=STONES)


def beam():
    """The light that falls from the tip of the tower, seen from outside: a cone that is brightest where one looks through most of it."""
    m = b.new_material('M_TowerBeam', unlit=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('use_translucency_vertex_fog', False)
    pins = {'N': node(m, 'VertexNormalWS'), 'V': node(m, 'CameraVectorWS'), 'U': node(m, 'TextureCoordinate'), 'P': node(m, 'WorldPosition'), 'O': node(m, 'ObjectPositionWS'), 'R': node(m, 'ObjectBounds'),
            'T': node(m, 'Time'), 'PD': node(m, 'PixelDepth'), 'SD': node(m, 'SceneDepth')}
    out(custom(m, NOISE + """
float2 a=normalize(N.xy+1e-5);
float through=pow(saturate(dot(normalize(N),V)),1.7), down=saturate((O.z+R.z-P.z)/(2.*R.z));       // 0 at the tip, 1 at the ground
float dust=f.fbm(float3(P.xy/900.,P.z/2600.+T*.03)), streak=f.fbm(float3(atan2(a.y,a.x)*5.,P.z/9000.,T*.02));
float fade=smoothstep(1.,.55,down)*lerp(1.,.35,down)*saturate((PD-900.)/2600.)*saturate((SD-PD)/500.);
return float3(.075,.240,.420)*through*fade*lerp(.55,1.35,dust)*lerp(.5,1.5,streak)*.85;""", pins), 'MP_EMISSIVE_COLOR')
    return finish(m)


def tip():
    """The light in its tip itself, a star one sees from everywhere."""
    m = b.new_material('M_TowerTip', unlit=True)
    m.set_editor_property('blend_mode', ue.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('use_translucency_vertex_fog', False)
    out(custom(m, 'float f=saturate(dot(normalize(N),V)); return float3(2.6,6.4,9.)*pow(f,420.)+float3(.20,.60,.95)*pow(f,60.)*.55+float3(.10,.32,.55)*pow(f,12.)*.30+float3(.03,.10,.17)*pow(f,3.)*.35;',
               {'N': node(m, 'VertexNormalWS'), 'V': node(m, 'CameraVectorWS')}), 'MP_EMISSIVE_COLOR')
    return finish(m)


def cloth():
    """Banners: dyed long ago, the dye has run and gone pale; a pair of antlers is drawn on them. uv: across and down, 0..1; they hang from above and the wind takes their end."""
    m = b.new_material('M_Banner', two_sided=True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'I': node(m, 'PerInstanceRandom')}
    col = custom(m, NOISE + """
float2 u=U.xy; float worn=f.fbm(float3(u.x*4.,u.y*7.,I*9.)), run=f.fbm(float3(u.x*22.,u.y*2.2,3.+I*5.)), weave=.5*f.n(float3(u.x*190.,u.y*60.,1.))+.5*f.n(float3(u.x*40.,u.y*620.,2.));
float3 dye=lerp(float3(.215,.030,.022),float3(.235,.105,.030),step(.62,I));
float3 c=lerp(dye,float3(.150,.122,.100),.62*smoothstep(.46,.74,worn)+.30*smoothstep(.5,.8,run));
c*=lerp(.50,1.15,weave)*lerp(1.,.42,smoothstep(.55,1.,u.y));
// antlers: two bows with tines, mirrored at the middle
float2 q=float2(abs(u.x-.5)*1.12,(.34-u.y)*4.);
float r=length(q-float2(.0,.36)), bow=abs(length(q-float2(.02,.42))-.30), line_=smoothstep(.030,.014,bow)*step(q.y,.62)*step(.02,q.x);
float2 a=q-float2(.20,.22), d=normalize(float2(.75,.62)); line_=max(line_,smoothstep(.024,.010,abs(a.x*d.y-a.y*d.x))*step(0.,dot(a,d))*step(dot(a,d),.17));
a=q-float2(.30,.42); d=normalize(float2(.55,.85)); line_=max(line_,smoothstep(.022,.010,abs(a.x*d.y-a.y*d.x))*step(0.,dot(a,d))*step(dot(a,d),.17));
line_=max(line_,smoothstep(.030,.012,abs(q.x))*step(-.30,q.y)*step(q.y,.12));
return lerp(c,float3(.40,.37,.31)*lerp(.55,1.,weave),line_*smoothstep(.72,.40,worn)*.85);""", pins)
    out(col, 'MP_BASE_COLOR')
    out(custom(m, 'return C*float3(.8,.8,.9);', {'C': col}), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.82), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.2), 'MP_SPECULAR')
    out(custom(m, """
float v=U.y, h=v*v; float a=I*6.283; float gust=.5+.5*sin(T*.41+P.x*.0011+P.y*.0009);
float3 out_=normalize(cross(R,float3(0,0,1))+1e-4);
return out_*((24.*gust+13.*sin(T*1.7-v*5.+a)+5.*sin(T*3.6-v*11.+U.x*4.+a))*h)+R*(5.*sin(T*1.3-v*4.+a)*h)+float3(0,0,1)*(7.*gust*h);""",
               {'U': pins['U'], 'I': pins['I'], 'T': node(m, 'Time'), 'P': node(m, 'WorldPosition'), 'R': across(m)}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def across(m):
    """The y of the thing itself, in the world."""
    n = node(m, 'Transform', transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    ue.MaterialEditingLibrary.connect_material_expressions(node(m, 'Constant3Vector', constant=ue.LinearColor(0, 1, 0, 1)), '', n, '')
    return n


GREEN = """
float up=saturate(U.x), plume=step(1.5,U.x);
float3 dry=float3(.200,.182,.128), fresh=float3(.060,.098,.066);
float2 far_=float2(sin(P.x*.0013+1.7*sin(P.y*.0011)),sin(P.y*.0017+1.3*sin(P.x*.0009)));
float3 c=lerp(fresh,dry,saturate(.42+.38*far_.x+.45*(frac(U.y*5.3+I)-.5)));
c*=lerp(.16,1.05,pow(up,1.2))*lerp(.72,1.22,frac(I*7.7+U.y));
return lerp(c,float3(.30,.275,.235),plume);"""


def creeper():
    """What hangs down the walls (creeper() in realm_mason.py). U.x: along a leaf from its stalk to its tip, below zero on the stems; U.y: a number of its own."""
    m = b.new_material('M_Creeper', two_sided=True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'I': node(m, 'PerInstanceRandom')}
    col = custom(m, """
float own=frac(U.y*7.3+I);
float3 c=lerp(float3(.018,.036,.027),float3(.052,.078,.046),own); c=lerp(c,float3(.120,.070,.034),step(.84,frac(own*5.7+.3*I))*.8);
c*=lerp(.55,1.15,saturate(U.x))*lerp(.7,1.2,frac(own*3.1));
return U.x<0.?float3(.040,.030,.022):c;""", pins)
    out(col, 'MP_BASE_COLOR')
    out(custom(m, 'return C*float3(.7,.95,.7);', {'C': col}), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.52), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.3), 'MP_SPECULAR')
    out(custom(m, 'float a=U.y*6.283; return float3(sin(T*1.3+a+P.z*.01),cos(T*1.1+a*1.7),.4*sin(T*1.7+a))*saturate(U.x)*.9;',
               {'U': pins['U'], 'T': node(m, 'Time'), 'P': node(m, 'WorldPosition')}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def leaf():
    """The leaves of the wood (realm_wood.py). U.x: from stalk to tip; U.y: a number of its own. Every tree has its own turn of the year: most of them faded copper, some still
    a dark green, some grey like ash."""
    m = b.new_material('M_Leaf', two_sided=True)
    m.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    pins = {'U': node(m, 'TextureCoordinate'), 'I': node(m, 'PerInstanceRandom')}
    col = custom(m, """
float own=frac(U.y*11.7+I*3.), tree=frac(I*7.13);
float3 copper=lerp(float3(.085,.036,.016),float3(.190,.096,.036),own), green=lerp(float3(.018,.036,.028),float3(.050,.074,.040),own), ash=lerp(float3(.050,.048,.066),float3(.105,.100,.120),own);
float3 c=lerp(copper,green,smoothstep(.52,.60,tree)); c=lerp(c,ash,smoothstep(.84,.88,tree));
c=lerp(c,copper,step(.86,frac(own*5.3+tree))*.7);
return c*lerp(.62,1.12,saturate(U.x))*lerp(.65,1.2,frac(own*3.7));""", pins)
    out(col, 'MP_BASE_COLOR')
    out(custom(m, 'return C*float3(.95,.85,.75);', {'C': col}), 'MP_SUBSURFACE_COLOR')
    out(node(m, 'Constant', r=.62), 'MP_ROUGHNESS')
    out(node(m, 'Constant', r=.2), 'MP_SPECULAR')
    out(custom(m, 'float a=U.y*6.283; return float3(sin(T*1.1+a+P.x*.004),cos(T*.9+a*1.7+P.y*.004),.6*sin(T*1.5+a))*(.4+saturate(U.x))*1.7;',
               {'U': pins['U'], 'T': node(m, 'Time'), 'P': node(m, 'WorldPosition')}), 'MP_WORLD_POSITION_OFFSET')
    return finish(m)


def plants():
    b.MATS = HOME + '/Materials'
    return dict(rocks(), Creeper=creeper(), Leaf=leaf(), Bark=bark('M_Bark', 0.), Reed=reed(), Meadow=reed('M_Meadow', GREEN, 5.), Shroom=shroom(), Beam=beam(), Tip=tip(), Banner=cloth())
