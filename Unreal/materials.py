"""Run once in Unreal Editor via Execute Python Script, before Play."""
import unreal as ue
ed=ue.EditorAssetLibrary
lib=ue.MaterialEditingLibrary
tools=ue.AssetToolsHelpers.get_asset_tools()
root='/Game/Tide'
if not ed.does_directory_exist(root):ed.make_directory(root)
P=ue.MaterialProperty
def create(name,unlit=False,transparent=False):
    path=root+'/'+name
    if ed.does_asset_exist(path):
        ue.log_warning('Existing material preserved '+path)
        return
    mat=tools.create_asset(name,root,ue.Material,ue.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True)
    if unlit:mat.set_editor_property('shading_model',ue.MaterialShadingModel.MSM_UNLIT)
    if transparent:mat.set_editor_property('blend_mode',ue.BlendMode.BLEND_TRANSLUCENT)
    def node(kind,x,y):
        return lib.create_material_expression(mat,getattr(ue,'MaterialExpression'+kind),x,y)
    def param(key,default,y):
        scalar=isinstance(default,float)
        n=node('ScalarParameter' if scalar else 'VectorParameter',-850,y)
        n.set_editor_property('parameter_name',key)
        n.set_editor_property('default_value',default if scalar else ue.LinearColor(*default))
        return n
    def output(n,target):
        if not lib.connect_material_property(n,'',target):raise ValueError(target)
    def custom(code,args,target,y,scalar=False):
        n=node('Custom',-395,y)
        inputs=[]
        for key in args:
            pin=ue.CustomInput()
            pin.set_editor_property('input_name',key)
            inputs.append(pin)
        n.set_editor_property('inputs',inputs)
        n.set_editor_property('code',code)
        n.set_editor_property('output_type',ue.CustomMaterialOutputType.CMOT_FLOAT1 if scalar else ue.CustomMaterialOutputType.CMOT_FLOAT3)
        for key,src in args.items():
            if not lib.connect_material_expressions(src,'',n,key):raise ValueError(key)
        output(n,target)
    if name=='M_Rock':
        output(param('Tint',(.3,.4,.5,1),0),P.MP_BASE_COLOR)
        output(param('Glow',(0,0,0,1),220),P.MP_EMISSIVE_COLOR)
        output(param('Rough',.8,450),P.MP_ROUGHNESS)
    elif name=='M_Sky':
        custom("""
float3 d=-normalize(ViewDir);
float2 p=d.xy/(0.4+abs(d.z));
float2 k=floor(p*150);
float h=frac(sin(dot(k,float2(12.33,61.5)))*4138.1);
float star=step(.968,h)*exp(-95*dot(frac(p*150)-.5,frac(p*150)-.5));
float filaments=sin(14*d.y+sin(23*d.x))+sin(37*d.y+d.x*22);
float f=exp(-abs(d.z-.52-.28*d.y)*5)*(.53+filaments*.18);
return float3(.012,.02,.086)+float3(.05,.48,.74)*f+star*4;
""",{'ViewDir':node('CameraVectorWS',-890,0)},P.MP_EMISSIVE_COLOR,0)
    else:
        args={'UVs':node('TextureCoordinate',-890,0),'ClockS':node('Time',-890,180)}
        if name=='M_Water':
            output(param('Tint',(.02,.15,.24,1),410),P.MP_BASE_COLOR)
            output(param('Rough',.09,660),P.MP_ROUGHNESS)
            custom("""
float a=sin(UVs.x*12+ClockS*1.3+sin(UVs.y*4));
float b=cos(UVs.y*6-ClockS+sin(UVs.x*9));
return normalize(float3(.065*a,.11*b,1));
""",args,P.MP_NORMAL,190)
            custom("return float3(.03,.15,.29)*pow(1-saturate(abs(ViewDir.z)),4);",
                   {'ViewDir':node('CameraVectorWS',-840,850)},P.MP_EMISSIVE_COLOR,460)
        else:
            custom("""
float stripe=pow(.5+.5*cos(95*UVs.x+4*UVs.y+ClockS),9);
return float3(.1,.86,2)+float3(1,2,3)*(stripe+pow(abs(UVs.y),6));
""",args,P.MP_EMISSIVE_COLOR,0)
            args['Amount']=param('Reveal',0.,440)
            custom("""
float f=.3+.2*sin(16*UVs.x+ClockS)*cos(11*UVs.y)+.35*abs(UVs.x);
return .64*smoothstep(f,f+.08,Amount);
""",args,P.MP_OPACITY,320,True)
    lib.recompile_material(mat)
    ed.save_loaded_asset(mat)
for name in ('M_Rock','M_Sky','M_Water','M_Ray'):
    create(name,name in ('M_Sky','M_Ray'),name=='M_Ray')
