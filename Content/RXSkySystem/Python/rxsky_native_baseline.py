"""Minimal native volume graph for the owned cloud functions."""
import unreal
import rxsky_baking as bake
from rxsky_uds_reference import ROOT

PATH=bake.ROOT+'/Materials/M_RXSkyBaking_NativeBaseline'
INSTANCE=bake.ROOT+'/Materials/MI_RXSkyBaking_NativeBaseline'

def build():
    if unreal.EditorAssetLibrary.does_asset_exist(PATH):
        raise RuntimeError('Inspect the existing native baseline before rebuilding.')
    mat=bake.asset(PATH,unreal.Material,unreal.MaterialFactoryNew)
    mat.set_editor_property('material_domain',unreal.MaterialDomain.MD_VOLUME)
    mat.set_editor_property('blend_mode',unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property('used_with_volumetric_cloud',True)
    mel=unreal.MaterialEditingLibrary
    wp=bake.expression(mat,unreal.MaterialExpressionWorldPosition,-900,0)
    attr=bake.expression(mat,unreal.MaterialExpressionCloudSampleAttribute,-900,250)
    cons=bake.expression(mat,unreal.MaterialExpressionMaterialFunctionCall,-500,0,
        material_function=unreal.load_asset(ROOT+'Materials/Material_Functions/Volumetric_Clouds_Conservative_Density'))
    ext=bake.expression(mat,unreal.MaterialExpressionMaterialFunctionCall,-100,0,
        material_function=unreal.load_asset(ROOT+'Materials/Material_Functions/Volumetric_Clouds_Extinction'))
    assert mel.connect_material_expressions(wp,'',cons,'Sample Position')
    assert mel.connect_material_expressions(attr,'NormAltitudeInLayer',cons,'NormAltitudeInLayer')
    assert mel.connect_material_expressions(wp,'',ext,'Sample Position')
    assert mel.connect_material_expressions(cons,'Conservative Density',ext,'Conservative Density')
    assert mel.connect_material_property(ext,'Extinction',unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    albedo=bake.expression(mat,unreal.MaterialExpressionConstant3Vector,100,300,
        constant=unreal.LinearColor(.225,.225,.225,1))
    assert mel.connect_material_property(albedo,'',unreal.MaterialProperty.MP_BASE_COLOR)
    emit=bake.expression(mat,unreal.MaterialExpressionMultiply,100,500,const_b=.1)
    assert mel.connect_material_expressions(ext,'Extinction',emit,'A')
    assert mel.connect_material_property(emit,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    bake.save(mat)
    mi=bake.asset(INSTANCE,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew)
    mel.set_material_instance_parent(mi,mat)
    for name,texture in (('Formation Texture','FormationVolume_Voxels'),
                         ('3D_Texture','3D_Cells_64_Voxels')):
        owned=unreal.load_asset(ROOT+'Textures/3D_Clouds/'+texture)
        if not owned:
            raise RuntimeError('Missing preserved owned volume: '+texture)
        mel.set_material_instance_texture_parameter_value(mi,name,owned)
    mel.update_material_instance(mi)
    bake.save(mi)
    return mat,mi

def add_lighting():
    mat=unreal.load_asset(PATH)
    mel=unreal.MaterialEditingLibrary
    if unreal.find_object(None,mat.get_path_name()+':MaterialExpressionVolumetricAdvancedMaterialOutput_0'):
        raise RuntimeError('Lighting already exists; inspect before changing.')
    advanced=bake.expression(mat,unreal.MaterialExpressionVolumetricAdvancedMaterialOutput,550,600,
        multi_scattering_approximation_octave_count=2,
        ray_march_volume_shadow=True,per_sample_phase_evaluation=False)
    for i,(name,pin,value) in enumerate((
        ('PhaseG','PhaseG',.85),('PhaseG2','PhaseG2',.4),('Phase Blend','PhaseBlend',.65),
        ('MultiScattering Contribution','MultiScatteringContribution',.85),
        ('MultiScattering Occlusion','MultiScatteringOcclusion',.5),
        ('Eccentricity','MultiScatteringEccentricity',.4))):
        p=bake.expression(mat,unreal.MaterialExpressionScalarParameter,200,700+i*120,
            parameter_name=name,default_value=value,group='Lighting')
        assert mel.connect_material_expressions(p,'',advanced,pin)
    ext=unreal.find_object(None,mat.get_path_name()+':MaterialExpressionMaterialFunctionCall_1')
    attr=unreal.find_object(None,mat.get_path_name()+':MaterialExpressionCloudSampleAttribute_0')
    from rxsky_regions import _custom
    ambient=_custom(mat,'Cloud ambient follows layer height',
        'return E * lerp(float3(.024171,.038339,.065459),float3(.042655,.067657,.115516),pow(saturate(H),3));',
        {'E':ext,'H':attr},unreal.CustomMaterialOutputType.CMOT_FLOAT3,200,350)
    assert mel.connect_material_expressions(ext,'Extinction',ambient,'E')
    assert mel.connect_material_expressions(attr,'NormAltitudeInLayer',ambient,'H')
    assert mel.connect_material_property(ambient,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    bake.save(mat)
    return mat

def add_distance_fade():
    """Taper distant density before the cloud tracing limit becomes visible."""
    mat=unreal.load_asset(PATH)
    mel=unreal.MaterialEditingLibrary
    if 'Distance Fade Start Km' in {str(n) for n in mel.get_scalar_parameter_names(mat)}:
        raise RuntimeError('Distance fade already exists; edit the instance parameters.')
    ext=unreal.find_object(None,mat.get_path_name()+':MaterialExpressionMaterialFunctionCall_1')
    wp=unreal.find_object(None,mat.get_path_name()+':MaterialExpressionWorldPosition_0')
    ambient=unreal.find_object(None,mat.get_path_name()+':MaterialExpressionCustom_0')
    camera=bake.expression(mat,unreal.MaterialExpressionCameraPositionWS,-500,-400)
    start=bake.expression(mat,unreal.MaterialExpressionScalarParameter,-500,-600,
        parameter_name='Distance Fade Start Km',default_value=15.0,group='Distance')
    end=bake.expression(mat,unreal.MaterialExpressionScalarParameter,-500,-800,
        parameter_name='Distance Fade End Km',default_value=45.0,group='Distance')
    from rxsky_regions import _custom
    final=_custom(mat,'Gradual horizon density fade',
        'float d=length(P-C)/100000.0; return E*(1-smoothstep(max(Start,0),max(End,Start+.1),d));',
        {'E':ext,'P':wp,'C':camera,'Start':start,'End':end},
        unreal.CustomMaterialOutputType.CMOT_FLOAT1,100,-300)
    assert mel.connect_material_expressions(ext,'Extinction',final,'E')
    assert mel.connect_material_expressions(final,'',ambient,'E')
    assert mel.connect_material_property(final,'',unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.recompile_material(mat)
    bake.save(mat)
    return mat


def add_fragment_cleanup():
    """Use coarse formation support to suppress isolated fine cloud fragments.

    The original functions remain intact. Coarse volume samples estimate
    nearby cloud mass. Both extinction and ambient use the same final density.
    Coordinates match the baseline's single-layer formation, including its
    scrolling and height shift. This baseline does not support a second layer.
    """
    mat = unreal.load_asset(PATH)
    mel = unreal.MaterialEditingLibrary
    if 'Fragment Cleanup' in {str(n) for n in mel.get_scalar_parameter_names(mat)}:
        raise RuntimeError('Fragment cleanup already exists; edit instance parameters.')
    cons = unreal.find_object(None, mat.get_path_name()+':MaterialExpressionMaterialFunctionCall_0')
    attr = unreal.find_object(None, mat.get_path_name()+':MaterialExpressionCloudSampleAttribute_0')
    distance = unreal.find_object(None, mat.get_path_name()+':MaterialExpressionCustom_1')
    ambient = unreal.find_object(None, mat.get_path_name()+':MaterialExpressionCustom_0')
    controls = {}
    settings = (('Strength', 'Fragment Cleanup', 1.0),
                ('SupportMip', 'Body Support Mip', 2.5),
                ('Cutoff', 'Body Support Threshold', .02),
                ('Softness', 'Body Support Softness', .05),
                ('RadiusKm', 'Fragment Preserve Radius Km', .25),
                ('Scale', 'Clouds Scale', 1200000.0),
                ('Time', 'Clouds B Time', .19416718185),
                ('Speed', 'Clouds B Speed', .7),
                ('ZShift', 'Z Formation Shift', 0.0),
                ('BaseMip', 'Clouds Mip Level', 0.0))
    for i, (key, name, value) in enumerate(settings):
        controls[key] = bake.expression(mat, unreal.MaterialExpressionScalarParameter,
            -900, -800-i*140, parameter_name=name, default_value=value,
            group='Fragment Cleanup' if i < 5 else 'Independent Cloud Settings')
    texture = bake.expression(mat, unreal.MaterialExpressionTextureObjectParameter,
        -500, -1000, parameter_name='Formation Texture',
        texture=unreal.load_asset(ROOT+'Textures/3D_Clouds/3D_Cells_32_Voxels'),
        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    from rxsky_regions import _custom
    final = _custom(mat, 'Suppress isolated fragments, preserve supported cloud edges',
        'float3 uv=float3(Position.xy/max(Scale,1),Time*Speed/100-H*ZShift); '
        'float mip=max(0,floor(BaseMip)+SupportMip); '
        'float radius=max(RadiusKm,0)*100000/max(Scale,1); '
        'float f=Texture3DSampleLevel(Formation,FormationSampler,uv,mip).r; '
        'f=max(f,Texture3DSampleLevel(Formation,FormationSampler,uv+float3(radius,0,0),mip).r); '
        'f=max(f,Texture3DSampleLevel(Formation,FormationSampler,uv-float3(radius,0,0),mip).r); '
        'f=max(f,Texture3DSampleLevel(Formation,FormationSampler,uv+float3(0,radius,0),mip).r); '
        'f=max(f,Texture3DSampleLevel(Formation,FormationSampler,uv-float3(0,radius,0),mip).r); '
        'float t=pow(max(1-Density/6.5,0),3)-.25; '
        'float body=saturate((f-t)/max(1-t,.05)); '
        'float support=smoothstep(Cutoff,Cutoff+max(Softness,.001),body); '
        'return E*lerp(1,support,saturate(Strength));',
        {'E': distance, 'Position': (cons, 'Unscaled Cloud Position'),
         'Density': (cons, 'Final Density'), 'H': (attr, 'NormAltitudeInLayer'),
         'Formation': texture, **controls},
        unreal.CustomMaterialOutputType.CMOT_FLOAT1, 650, -300)
    assert mel.connect_material_expressions(final, '', ambient, 'E')
    assert mel.connect_material_property(final, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.recompile_material(mat)
    bake.save(mat)
    return mat
