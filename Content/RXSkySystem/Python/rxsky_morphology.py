"""Native formation-stage morphology study; original assets stay read-only.

Rising, spreading and broken fields blend into the original formation sample
inside the owned function. Morphology Enabled=0 preserves that original path.
LowDetail is a diagnostic instance with globally reduced fine erosion; use the
normal instance when comparing the far horizon or preparing the eventual bake.
"""
import unreal
import rxsky_baking as bake
import rxsky_shape_study as shape
from rxsky_regions import _custom

ROOT=bake.ROOT
PARENT=ROOT+'/Materials/M_RXSkyBaking_Morphology'
INSTANCE=ROOT+'/Materials/MI_RXSkyBaking_Morphology'
BLOCKOUT=ROOT+'/Materials/MI_RXSkyBaking_Morphology_LowDetail'
FUNCTION=ROOT+'/Materials/Functions/MF_RXSkyBaking_MorphologyFormationDensity'
SOURCE_FUNCTION=ROOT+'/ReferenceUDS/Materials/Material_Functions/Volumetric_Clouds_Conservative_Density'

CONTROLS=(
 ('MEnabled','Morphology Enabled',.45),
 ('Contrast','Morphology Region Contrast',3),
 ('Rise','Rising Amount',1.2),
 ('Spread','Spreading Amount',.85),
 ('Broken','Broken Cluster Amount',.65),
 ('Evolution','Vertical Formation Evolution',.015),
 ('MScale','Morphology Horizontal Scale',1),
 ('SupportLevel','Morphology Support Mip',1.25),
 ('Bias','Morphology Density Bias',.04),
)

WEIGHTS=r'''
float type=saturate((region.g-.5)*clamp(Contrast,.1,6)+.5);
float3 w=float3(1-smoothstep(.25,.43,type),0,smoothstep(.57,.75,type));
w.y=1-w.x-w.z;
w*=max(float3(Rise,Spread,Broken),0);
float weightSum=w.x+w.y+w.z;
w=weightSum>.0001?w/weightSum:float3(0,1,0);
'''

FORMATION_CODE=r'''
struct Morphology {
 float2 sample(Texture3D tex,SamplerState texSampler,float2 uv,float h,float z,
               float evolution,float scale,float3 weights,float mip) {
    float2 q=uv/max(scale,.25);
    float2 result=0;
    // These are separately scaled fields, not absolute position / varying scale.
    if(weights.x>0) {
      float3 p=float3(q*.9+float2(.025,-.018)*h*h,z+h*evolution);
      float4 f=Texture3DSampleLevel(tex,texSampler,p,mip);
      result+=float2(f.r-.035*h*h,f.b)*weights.x;
    }
    if(weights.y>0) {
      float2 r=float2(q.x*.8+q.y*.6,-q.x*.6+q.y*.8);
      float3 p=float3(lerp(q,r,.3)*float2(.8,1.15),z+h*evolution*.25);
      float4 f=Texture3DSampleLevel(tex,texSampler,p,mip);
      result+=float2(f.r+.012,f.b)*weights.y;
    }
    if(weights.z>0) {
      float2 r=float2(q.x*.94-q.y*.342,q.x*.342+q.y*.94);
      float4 group=Texture3DSampleLevel(tex,texSampler,float3(q*.7,z),mip);
      float4 f=Texture3DSampleLevel(tex,texSampler,float3(r*1.35+float2(.01,-.02),z+h*evolution*.55),mip);
      result+=float2(min(f.r-.015,group.r+.035),f.b)*weights.z;
    }
    return saturate(result);
 }
};
float2 regionUV=(P.xy-Origin.xy)*.00001/max(Domain,1)+.5;
float4 region=Texture2DSampleLevel(Regions,RegionsSampler,saturate(regionUV),0);
''' + WEIGHTS + r'''
float km=length((P.xy-Origin.xy)*.00001);
float influence=saturate(Enabled)*saturate(MEnabled)*(1-smoothstep(max(FarStart,0),max(FarEnd,FarStart+.1),km));
float2 uv=(Q.xy+CloudPosition.xy)/max(Scale,1);
float z=Time*Speed/100;
Morphology m;
float2 value=m.sample(Formation,FormationSampler,uv,H,z,clamp(Evolution,0,1),MScale,w,max(0,floor(BaseMip)));
float2 support=m.sample(Formation,FormationSampler,uv,H,z,clamp(Evolution,0,1),MScale,w,
                       max(0,floor(BaseMip))+clamp(SupportLevel,0,3));
value.x=saturate(value.x+clamp(Bias,-.15,.15));
// Small padding on the same coarse evaluator preserves attached thin edges.
float supported=saturate(support.x+clamp(Bias,-.15,.15)+.025);
return float4(value,supported,influence);
'''

HEIGHT_CODE=WEIGHTS+r'''
float morphInfluence=influence*saturate(MEnabled);
float growthType=dot(w,float3(1.7,.58,.95));
float hMorph=h/max(h+growthType*(1-h),.0001);
float hNext=lerp(h,hMorph,morphInfluence);
q.z+=(hNext-h)*max(ShellKm,.01)*100000;
return float4(q,hNext);
'''


def _node(owner,name):
    value=unreal.find_object(None,owner.get_path_name()+':'+name)
    if not value:
        raise RuntimeError('Missing owned graph node: '+name)
    return value


def _function_input(function,name,preview,x,y):
    mel=unreal.MaterialEditingLibrary
    node=mel.create_material_expression_in_function(function,unreal.MaterialExpressionFunctionInput,x,y)
    node.set_editor_property('input_name',name)
    node.set_editor_property('input_type',unreal.FunctionInputType.FUNCTION_INPUT_SCALAR)
    value=node.get_editor_property('preview_value')
    value.set_editor_property('x',preview)
    node.set_editor_property('preview_value',value)
    node.set_editor_property('use_preview_value_as_default',False)
    return node


def build():
    bake.require_bake_map()
    for path in (PARENT,INSTANCE,BLOCKOUT,FUNCTION):
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Morphology candidate exists; inspect before modifying: '+path)
    mel=unreal.MaterialEditingLibrary
    function=shape._duplicate(SOURCE_FUNCTION,FUNCTION)
    nodes={}
    for name,preview in (('Morphology Body',.5),('Morphology Floor',.5)):
        node=_function_input(function,name,preview,-2500,100 if name.endswith('Body') else 300)
        nodes[name]=node
    _blend_function(function,nodes['Morphology Body'],nodes['Morphology Floor'])
    mel.update_material_function(function)
    bake.save(function)
    return _build_material(function)


def _blend_function(function,body,floor):
    """Blend against the untouched native formation sample before thresholding."""
    mel=unreal.MaterialEditingLibrary
    mix=_function_input(function,'Morphology Influence',0,-2500,500)
    original=_node(function,'MaterialExpressionTextureSampleParameterVolume_0')
    for index,(channel,node,decl) in enumerate((('R',body,'MaterialExpressionNamedRerouteDeclaration_16'),
                                               ('B',floor,'MaterialExpressionNamedRerouteDeclaration_17'))):
        blend=mel.create_material_expression_in_function(function,unreal.MaterialExpressionLinearInterpolate,-2200,100+index*250)
        assert mel.connect_material_expressions(original,channel,blend,'A')
        assert mel.connect_material_expressions(node,'',blend,'B')
        assert mel.connect_material_expressions(mix,'',blend,'Alpha')
        assert mel.connect_material_expressions(blend,'',_node(function,decl),'None')


def _build_material(function):
    mel=unreal.MaterialEditingLibrary
    mat=shape._duplicate(shape.PARENT,PARENT)
    cons=_node(mat,'MaterialExpressionMaterialFunctionCall_0')
    assert cons.set_material_function(function)
    names=set(map(str,mel.get_material_expression_input_names(cons)))
    required={'Sample Position','NormAltitudeInLayer','Morphology Body','Morphology Floor','Morphology Influence'}
    if names!=required:
        raise RuntimeError('Morphology function input collection is incomplete: '+str(sorted(names)))
    pos=_node(mat,'MaterialExpressionComponentMask_0')
    height=_node(mat,'MaterialExpressionComponentMask_1')
    assert mel.connect_material_expressions(pos,'',cons,'Sample Position')
    assert mel.connect_material_expressions(height,'',cons,'NormAltitudeInLayer')
    controls={key:bake.expression(mat,unreal.MaterialExpressionScalarParameter,-3500,600+i*130,
        parameter_name=name,default_value=value,group='14 Morphology / Coarse Growth') for i,(key,name,value) in enumerate(CONTROLS)}
    # Find existing top-level parameters without traversing or editing functions.
    def parameter(cls,name):
        for i in range(100):
            n=unreal.find_object(None,mat.get_path_name()+':'+cls.__name__+'_'+str(i))
            if n and str(n.get_editor_property('parameter_name'))==name:
                return n
        raise RuntimeError('Missing top-level parameter: '+name)
    wp=_node(mat,'MaterialExpressionWorldPosition_0')
    coord=_node(mat,'MaterialExpressionCustom_3')
    inputs=list(coord.get_editor_property('inputs'))
    for key in ('MEnabled','Contrast','Rise','Spread','Broken'):
        inp=unreal.CustomInput()
        inp.set_editor_property('input_name',key)
        inputs.append(inp)
    coord.set_editor_property('inputs',inputs)
    for key in ('MEnabled','Contrast','Rise','Spread','Broken'):
        assert mel.connect_material_expressions(controls[key],'',coord,key)
    assert shape.COORD_CODE.endswith('return float4(q,h);\n')
    coord.set_editor_property('code',shape.COORD_CODE.replace('return float4(q,h);',HEIGHT_CODE))
    cloud_pos=bake.expression(mat,unreal.MaterialExpressionVectorParameter,-3500,200,
        parameter_name='Clouds Position',default_value=unreal.LinearColor(4510,250,-1255,1))
    sampler_sources={'P':wp,'Q':pos,'H':height,'CloudPosition':cloud_pos,**controls,
        'Enabled':parameter(unreal.MaterialExpressionScalarParameter,'Shape Enabled'),
        'Origin':parameter(unreal.MaterialExpressionVectorParameter,'Shape Origin Cm'),
        'Regions':parameter(unreal.MaterialExpressionTextureObjectParameter,'Shape Regions'),
        'Formation':parameter(unreal.MaterialExpressionTextureObjectParameter,'Formation Texture')}
    for key,name in (('Domain','Region Domain Km'),('FarStart','Shape Far Preserve Start Km'),
                     ('FarEnd','Shape Far Preserve End Km'),('Scale','Clouds Scale'),('Time','Clouds B Time'),
                     ('Speed','Clouds B Speed'),('ZShift','Z Formation Shift'),('BaseMip','Clouds Mip Level')):
        sampler_sources[key]=parameter(unreal.MaterialExpressionScalarParameter,name)
    sampler=_custom(mat,'Height-evolving formation: rising, spreading and supported clusters',FORMATION_CODE,
        sampler_sources,unreal.CustomMaterialOutputType.CMOT_FLOAT4,-1700,-1200)
    channels={}
    for i,name in enumerate(('r','g','b','a')):
        channels[name]=bake.expression(mat,unreal.MaterialExpressionComponentMask,-1400,-1200+i*130,
            r=name=='r',g=name=='g',b=name=='b',a=name=='a')
        assert mel.connect_material_expressions(sampler,'',channels[name],'')
    return _finish_material(mat,cons,channels)


def _finish_material(mat,cons,channels):
    mel=unreal.MaterialEditingLibrary
    assert mel.connect_material_expressions(channels['r'],'',cons,'Morphology Body')
    assert mel.connect_material_expressions(channels['g'],'',cons,'Morphology Floor')
    assert mel.connect_material_expressions(channels['a'],'',cons,'Morphology Influence')
    cleanup=_node(mat,'MaterialExpressionCustom_2')
    old_code=cleanup.get_editor_property('code')
    tail='return E*lerp(1,support,saturate(Strength));'
    assert tail in old_code
    new_tail='''float mixedFormation=lerp(f,NewFormation,saturate(MorphInfluence));
float newBody=saturate((mixedFormation-t)/max(1-t,.05));
float newSupport=smoothstep(Cutoff,Cutoff+max(Softness,.001),newBody);
support=newSupport;
return E*lerp(1,support,saturate(Strength));'''
    cleanup.set_editor_property('code',old_code.replace(tail,new_tail))
    inputs=list(cleanup.get_editor_property('inputs'))
    for key in ('NewFormation','MorphInfluence'):
        inp=unreal.CustomInput()
        inp.set_editor_property('input_name',key)
        inputs.append(inp)
    cleanup.set_editor_property('inputs',inputs)
    assert mel.connect_material_expressions(channels['b'],'',cleanup,'NewFormation')
    assert mel.connect_material_expressions(channels['a'],'',cleanup,'MorphInfluence')
    mel.recompile_material(mat)
    bake.save(mat)
    for path,blockout in ((INSTANCE,False),(BLOCKOUT,True)):
        mi=shape._duplicate(shape.INSTANCE,path)
        mel.set_material_instance_parent(mi,mat)
        for key,name,value in CONTROLS:
            mel.set_material_instance_scalar_parameter_value(mi,name,value)
        if blockout:
            for name,value in (('High Frequency Noise',.03),('HF Distortion',.06),
                               ('3D Erosion',.55),('Medium Shape Strength',0)):
                mel.set_material_instance_scalar_parameter_value(mi,name,value)
        mel.update_material_instance(mi)
        bake.save(mi)
    return {'parent':PARENT,'function':FUNCTION,'candidate':INSTANCE,'blockout':BLOCKOUT}


def apply(blockout=False,save=False):
    bake.require_bake_map()
    mi=unreal.load_asset(BLOCKOUT if blockout else INSTANCE)
    if not mi:
        raise RuntimeError('Build the morphology candidate first.')
    actor=bake.cloud_actor()
    cloud=actor.get_component_by_class(unreal.VolumetricCloudComponent)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi,'Shape Shell Thickness Km',
        cloud.get_editor_property('layer_height'))
    unreal.MaterialEditingLibrary.update_material_instance(mi)
    actor.modify()
    cloud.modify()
    cloud.set_material(mi)
    if save:
        assert bake.save(mi)
        assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return mi.get_path_name()
