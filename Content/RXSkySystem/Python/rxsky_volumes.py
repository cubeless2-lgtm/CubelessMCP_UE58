"""Five-cloud volume sculpt study using native legacy material expressions."""
import math
import unreal
import rxsky_baking as bake
from rxsky_regions import _custom

MATERIAL = bake.ROOT + '/Materials/M_RXSkyBaking_VolumeSculpt'
INSTANCE = bake.ROOT + '/Materials/MI_RXSkyBaking_VolumeSculpt'

CODE = r'''
struct SculptFunctions {
 float cloud(Texture3D tex,SamplerState samp,float3 position,float altitude,float3 center,float base,float width,float height,float yaw,float variation,float erosion,float edge) {
  float3 p=float3((position.xy-center.xy)*.00001,altitude*.00001-base);
  float a=radians(yaw), cs=cos(a), sn=sin(a);
  p.xy=float2(cs*p.x+sn*p.y,-sn*p.x+cs*p.y)/max(width*.5,.05);
  p.z/=max(height*.5,.05);
  if(abs(p.x)>1.7 || abs(p.y)>1.1 || p.z<-.2 || p.z>2.8) return 0;
  float3 q=p+variation*float3(2.13,.71,1.31);
  // The envelope defines a weather region, not a union of sculpted spheres.
  float4 formation=tex.SampleLevel(samp,q*.37,0);
  float macro=formation.r*.75+formation.g*.25;
  float radial=length(p.xy/float2(1.45,.94));
  float region=1-smoothstep(.30,1.0,radial);
  float profile=smoothstep(.015,.18,p.z)*(1-smoothstep(.75,2.15,p.z));
  float coarse=saturate((macro-(1-region*.72))/max(region*.72,.01))*profile;
  if(coarse<=0) return 0;
  float detail=tex.SampleLevel(samp,q*1.6,0).g;
  float fine=tex.SampleLevel(samp,q*3.9,1).b;
  float erosionField=(1-detail)*.72+(1-fine)*.28;
  float density=saturate((coarse-erosionField*max(erosion,0)*.32)/max(.14,edge*4));
  return density*profile;
 }
};
SculptFunctions f;
float body=f.cloud(Position,Altitude,HeroCenter,HeroBaseKm+RegionHeightOffsetKm,HeroWidthKm*RegionScale,HeroHeightKm*RegionThickness,HeroYawDegrees,0,Erosion,EdgeSoftness);
body+=f.cloud(Position,Altitude,Hero2Center,Hero2BaseKm,Hero2WidthKm,Hero2HeightKm,Hero2YawDegrees,2,Erosion,EdgeSoftness)*Hero2Density;
body+=f.cloud(Position,Altitude,Hero3Center,Hero3BaseKm,Hero3WidthKm,Hero3HeightKm,Hero3YawDegrees,5,Erosion,EdgeSoftness)*Hero3Density;
body+=f.cloud(Position,Altitude,Hero4Center,Hero4BaseKm,Hero4WidthKm,Hero4HeightKm,Hero4YawDegrees,7,Erosion,EdgeSoftness)*Hero4Density;
body+=f.cloud(Position,Altitude,Hero5Center,Hero5BaseKm,Hero5WidthKm,Hero5HeightKm,Hero5YawDegrees,11,Erosion,EdgeSoftness)*Hero5Density;
float distanceKm=length(Position.xy-CaptureCenter.xy)*.00001;
float far=smoothstep(FarStartKm,max(FarStartKm+.1,FarEndKm),distanceKm);
// Broad weather patches break the uniform mid-distance carpet; distant haze stays.
float2 weatherUV=(Position.xy-CaptureCenter.xy)*.00001;
float weatherA=CloudNoise.SampleLevel(CloudNoiseSampler,float3(weatherUV/24.0,.37),2).r;
float weatherB=CloudNoise.SampleLevel(CloudNoiseSampler,float3(weatherUV/9.7+3.17,.71),2).g;
float patches=smoothstep(.46,.72,weatherA*.72+weatherB*.28);
float midWeight=smoothstep(6,11,distanceKm)*(1-smoothstep(23,34,distanceKm));
float distribution=lerp(1,lerp(.08,1,patches),midWeight);
// A shallow, continuous middle layer replaces small repeated source-cloud fragments.
float layerZ=(Altitude*.00001-2.6)/.85;
float layerProfile=smoothstep(0,.12,layerZ)*(1-smoothstep(.55,1,layerZ));
float middle=0;
if(layerProfile>0 && distanceKm>7 && distanceKm<36) {
 float3 layerUV=float3(weatherUV/7.3,layerZ*.35+.17);
 float formation=CloudNoise.SampleLevel(CloudNoiseSampler,layerUV,1).r;
 float erosion=CloudNoise.SampleLevel(CloudNoiseSampler,layerUV*3.5,2).g;
 float coverage=lerp(.56,.73,patches);
 middle=saturate((formation-(1-coverage))/coverage-(1-erosion)*.12);
 middle=smoothstep(.10,.40,middle)*layerProfile;
 middle*=smoothstep(7,11,distanceKm)*(1-smoothstep(27,36,distanceKm));
}
float horizon=smoothstep(24,36,distanceKm);
return lerp(Original,Original*far*horizon+ (body+middle*.65)*max(DensityPerM,0),saturate(Enabled));
'''
CODE = CODE.replace('f.cloud(Position,', 'f.cloud(CloudNoise,CloudNoiseSampler,Position,')


def apply_texture_density():
    """Owned volume-noise sampling with separate formation/profile/erosion."""
    bake.require_bake_map()
    mat=unreal.load_asset(MATERIAL)
    node=unreal.find_object(None,MATERIAL+'.M_RXSkyBaking_VolumeSculpt:MaterialExpressionCustom_4')
    inputs=list(node.get_editor_property('inputs'))
    if 'CloudNoise' not in [str(i.get_editor_property('input_name')) for i in inputs]:
        item=unreal.CustomInput()
        item.set_editor_property('input_name','CloudNoise')
        inputs.append(item)
        node.set_editor_property('inputs',inputs)
        texture=bake.expression(mat,unreal.MaterialExpressionTextureObjectParameter,-2300,6800,
            parameter_name='SculptFormationNoise',texture=unreal.load_asset(bake.ROOT+'/Textures/VT_RXSkyBaking_FilteredNoise'))
        assert unreal.MaterialEditingLibrary.connect_material_expressions(texture,'',node,'CloudNoise')
    node.set_editor_property('code',CODE)
    node.set_editor_property('description','Volume texture formation, altitude profile and separate edge erosion')
    unreal.MaterialEditingLibrary.recompile_material(mat)

EXTRA_SCALARS=dict(Hero2BaseKm=3.0,Hero2WidthKm=2.8,Hero2HeightKm=2.0,Hero2YawDegrees=70,Hero2Density=.85,
    Hero3BaseKm=4.3,Hero3WidthKm=3.6,Hero3HeightKm=3.0,Hero3YawDegrees=110,Hero3Density=.9)
EXTRA_VECTORS=dict(Hero2Center=(730144,-392614,0,0),Hero3Center=(1050144,-12614,0,0))
for _index in (4,5):
    EXTRA_SCALARS.update({f'Hero{_index}BaseKm':3.0,f'Hero{_index}WidthKm':3.0,
        f'Hero{_index}HeightKm':2.6,f'Hero{_index}YawDegrees':90,f'Hero{_index}Density':1})
    EXTRA_VECTORS[f'Hero{_index}Center']=(0,0,0,0)


def upgrade_five_heroes():
    mat=unreal.load_asset(MATERIAL)
    node=unreal.find_object(None,MATERIAL+'.M_RXSkyBaking_VolumeSculpt:MaterialExpressionCustom_4')
    inputs=list(node.get_editor_property('inputs'))
    names=[str(i.get_editor_property('input_name')) for i in inputs]
    if 'Hero4Center' in names:
        raise RuntimeError('Five-hero inputs already exist; inspect before updating.')
    sources={}
    for name,value in EXTRA_SCALARS.items():
        if name not in names:
            sources[name]=bake.expression(mat,unreal.MaterialExpressionScalarParameter,-3600,10000,
                parameter_name='Sculpt'+name,default_value=float(value),group='10 Five heroes')
    for name,value in EXTRA_VECTORS.items():
        if name not in names:
            sources[name]=bake.expression(mat,unreal.MaterialExpressionVectorParameter,-4000,10000,
                parameter_name='Sculpt'+name+'Cm',default_value=unreal.LinearColor(*value),group='10 Five heroes')
    for name in sources:
        item=unreal.CustomInput()
        item.set_editor_property('input_name',name)
        inputs.append(item)
    node.set_editor_property('inputs',inputs)
    for name,source in sources.items():
        assert unreal.MaterialEditingLibrary.connect_material_expressions(source,'',node,name)
    node.set_editor_property('code',CODE)
    node.set_editor_property('description','Five 360-degree hero clusters with secondary puffs and internal density variation')
    unreal.MaterialEditingLibrary.recompile_material(mat)


def distribute_five():
    mi=unreal.load_asset(INSTANCE)
    mel=unreal.MaterialEditingLibrary
    layout=[(0,7,2.56,1.7,.9),(72,8,3.0,4.6,1.25),(144,9.5,4.0,5.2,1.7),
            (216,7,2.8,2.4,1.0),(288,11,3.6,3.4,1.2)]
    for i,(azimuth,distance,base,width,height) in enumerate(layout,1):
        name='Hero' if i==1 else f'Hero{i}'
        angle=math.radians(azimuth)
        center=unreal.LinearColor(30144.592+math.cos(angle)*distance*100000,
            -12614.359+math.sin(angle)*distance*100000,0,0)
        mel.set_material_instance_vector_parameter_value(mi,'Sculpt'+name+'CenterCm',center)
        for suffix,value in dict(BaseKm=base,WidthKm=width,HeightKm=height,YawDegrees=azimuth+90).items():
            mel.set_material_instance_scalar_parameter_value(mi,'Sculpt'+name+suffix,value)
    mel.update_material_instance(mi)
    bake.save(mi)
    return layout


def upgrade_three_heroes():
    mat=unreal.load_asset(MATERIAL)
    node=unreal.find_object(None,MATERIAL+'.M_RXSkyBaking_VolumeSculpt:MaterialExpressionCustom_4')
    assert node
    inputs=list(node.get_editor_property('inputs'))
    names=[str(i.get_editor_property('input_name')) for i in inputs]
    if 'Hero2Center' in names:
        raise RuntimeError('Three-hero inputs already exist; inspect before updating.')
    sources={}
    for index,(name,value) in enumerate(EXTRA_SCALARS.items()):
        sources[name]=bake.expression(mat,unreal.MaterialExpressionScalarParameter,-3000,9200+index*140,
            parameter_name='Sculpt'+name,default_value=float(value),group='10 Three heroes')
    for name,value in EXTRA_VECTORS.items():
        sources[name]=bake.expression(mat,unreal.MaterialExpressionVectorParameter,-3400,9200,
            parameter_name='Sculpt'+name+'Cm',default_value=unreal.LinearColor(*value),group='10 Three heroes')
    for name in sources:
        item=unreal.CustomInput()
        item.set_editor_property('input_name',name)
        inputs.append(item)
    node.set_editor_property('inputs',inputs)
    for name,source in sources.items():
        assert unreal.MaterialEditingLibrary.connect_material_expressions(source,'',node,name)
    node.set_editor_property('code',CODE)
    node.set_editor_property('description','Three distinct clusters with secondary puffs and varying internal density')
    unreal.MaterialEditingLibrary.recompile_material(mat)


def install(graph):
    if unreal.EditorAssetLibrary.does_asset_exist(MATERIAL):
        raise RuntimeError('Sculpt asset exists; inspect before editing.')
    mat=unreal.EditorAssetLibrary.duplicate_asset(bake.MATERIAL,MATERIAL)
    assert mat
    mel=unreal.MaterialEditingLibrary
    roots={r['property']:r for r in graph['material_properties'] if r['connected']}
    def copied(path):
        return unreal.find_object(None,MATERIAL+'.M_RXSkyBaking_VolumeSculpt:'+path.split(':')[-1])
    sources={'Original':(copied(roots['MP_SubsurfaceColor']['object_path']),roots['MP_SubsurfaceColor'].get('output',''))}
    sources['Position']=bake.expression(mat,unreal.MaterialExpressionWorldPosition,-2000,7000)
    sources['CloudNoise']=bake.expression(mat,unreal.MaterialExpressionTextureObjectParameter,-2300,6800,
        parameter_name='SculptFormationNoise',texture=unreal.load_asset(bake.ROOT+'/Textures/VT_RXSkyBaking_FilteredNoise'))
    altitude=bake.expression(mat,unreal.MaterialExpressionCloudSampleAttribute,-2000,7200)
    sources['Altitude']=(altitude,'Altitude')
    defaults=dict(Enabled=1,HeroBaseKm=2.56,HeroWidthKm=4.0,HeroHeightKm=2.4,HeroYawDegrees=90,
        DensityPerM=.0015,Erosion=.20,EdgeSoftness=.025,FarStartKm=8,FarEndKm=16,
        RegionScale=1,RegionHeightOffsetKm=0,RegionThickness=1,**EXTRA_SCALARS)
    for i,(name,value) in enumerate(defaults.items()):
        sources[name]=bake.expression(mat,unreal.MaterialExpressionScalarParameter,-2600,7000+i*140,
            parameter_name='Sculpt'+name,default_value=float(value),group='09 Volume sculpt')
    for name,value in [('HeroCenter',unreal.LinearColor(583668,291656,0,0)),
                       ('CaptureCenter',unreal.LinearColor(30144.592,-12614.359,0,0))]+[(k,unreal.LinearColor(*v)) for k,v in EXTRA_VECTORS.items()]:
        sources[name]=bake.expression(mat,unreal.MaterialExpressionVectorParameter,-2000,7600,
            parameter_name='Sculpt'+name+'Cm',default_value=value,group='09 Volume sculpt')
    density=_custom(mat,'Five unequal ellipsoid lobes; erosion only at contour',CODE,sources,
        unreal.CustomMaterialOutputType.CMOT_FLOAT1,3000,1000)
    assert mel.connect_material_property(density,'',unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    assert mel.connect_material_expressions(density,'',copied(roots['MP_EmissiveColor']['object_path']),'A')
    mel.recompile_material(mat)
    mi=unreal.EditorAssetLibrary.duplicate_asset(bake.INSTANCE,INSTANCE)
    assert mi
    mel.set_material_instance_parent(mi,mat)
    # Restore the untouched original distribution for the distant input branch.
    mel.set_material_instance_scalar_parameter_value(mi,'RegionEnabled',0)
    for key,value in {'Phase A':.25,'Phase B':-.15,'Phasey Phasey':.7,'MS C':.45,'MS Occ':.55,'MS Ec':.5}.items():
        mel.set_material_instance_scalar_parameter_value(mi,key,value)
    advanced=unreal.find_object(None,MATERIAL+'.M_RXSkyBaking_VolumeSculpt:MaterialExpressionVolumetricAdvancedMaterialOutput_0')
    advanced.set_editor_property('multi_scattering_approximation_octave_count',1)
    mel.update_material_instance(mi)
    bake.save(mi)
    distribute_five()
    return MATERIAL


def activate():
    bake.require_bake_map()
    bake.cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent).set_material(unreal.load_asset(INSTANCE))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
