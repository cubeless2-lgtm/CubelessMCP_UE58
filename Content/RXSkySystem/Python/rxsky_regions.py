"""Native material authoring for generated RXSky cloud regions."""
import unreal
import rxsky_baking as bake


def _custom(mat, description, code, sources, output, x, y):
    node = bake.expression(mat, unreal.MaterialExpressionCustom, x, y,
        description=description, code=code, output_type=output)
    inputs = []
    for name in sources:
        item = unreal.CustomInput()
        item.set_editor_property('input_name', name)
        inputs.append(item)
    node.set_editor_property('inputs', inputs)
    for name, source in sources.items():
        if isinstance(source, tuple):
            source, pin = source
        else:
            pin = ''
        assert unreal.MaterialEditingLibrary.connect_material_expressions(source, pin, node, name)
    return node


def install(graph):
    mat = unreal.load_asset(bake.MATERIAL)
    mel = unreal.MaterialEditingLibrary
    if 'RegionEnabled' in [str(p) for p in mel.get_scalar_parameter_names(mat)]:
        raise RuntimeError('Region graph already exists. Inspect it before reinstalling.')
    controls = {}
    defaults = dict(RegionEnabled=1, RegionDomainKm=60, RegionRotationDegrees=0,
        RegionThreshold=.10, RegionEdgeSoftness=.5, RegionBaseMinKm=2.4,
        RegionBaseMaxKm=3.8, RegionThicknessMinKm=1.3, RegionThicknessMaxKm=3.0,
        RegionHeightFeatherKm=.25, RegionScaleMin=.65, RegionScaleMax=1.8,
        RegionFarPreserveStartKm=10, RegionFarPreserveEndKm=20, RegionDensityMultiplier=8)
    for i, (name, value) in enumerate(defaults.items()):
        controls[name] = bake.expression(mat, unreal.MaterialExpressionScalarParameter, -6400, 4000+i*150,
            parameter_name=name, default_value=float(value), group='07 Generated regions / Global')
    for i in range(9):
        for j, (suffix, value) in enumerate((('Scale', 1), ('HeightOffsetKm', 0), ('Thickness', 1))):
            name = f'Region{i+1:02d}{suffix}'
            controls[name] = bake.expression(mat, unreal.MaterialExpressionScalarParameter, -7000-i*220, 6200+j*180,
                parameter_name=name, default_value=float(value), group=f'08 Region {i+1:02d}',
                desc='Regional multiplier' if suffix != 'HeightOffsetKm' else 'Regional altitude offset in kilometers')
    center = bake.expression(mat, unreal.MaterialExpressionVectorParameter, -6500, 3600,
        parameter_name='RegionCenterCm', default_value=unreal.LinearColor(30144.592, -12614.359, 0, 0),
        group='07 Generated regions / Global', desc='Mask center in world centimeters; XY only')
    position = bake.expression(mat, unreal.MaterialExpressionWorldPosition, -6500, 3400)
    altitude = bake.expression(mat, unreal.MaterialExpressionCloudSampleAttribute, -6500, 3200)
    textures = {}
    for i, suffix in enumerate(('Layout', 'Anchors')):
        textures[suffix] = bake.expression(mat, unreal.MaterialExpressionTextureObjectParameter, -6100, 3500+i*180,
            parameter_name='Region'+suffix, texture=unreal.load_asset(bake.ROOT+'/Textures/T_Regions137_'+suffix),
            sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, group='07 Generated regions / Global')
    coords = '''
float enabled=saturate(RegionEnabled);
float angle=radians(RegionRotationDegrees), cs=cos(angle), sn=sin(angle);
float2 delta=Position.xy-Center.xy;
float farBlend=smoothstep(RegionFarPreserveStartKm,max(RegionFarPreserveStartKm+.1,RegionFarPreserveEndKm),length(delta)*.00001);
float2 local=float2(cs*delta.x+sn*delta.y,-sn*delta.x+cs*delta.y);
float domain=max(RegionDomainKm,.1)*100000;
float2 uv=local/domain+.5;
float4 m=Texture2DSampleLevel(Layout,LayoutSampler,saturate(uv),0);
float4 anchor=Texture2DSampleLevel(Anchors,AnchorsSampler,saturate(uv),0);
'''
    arrays = '\n'.join('float '+key+'[9]={'+','.join(f'Region{i:02d}{suffix}' for i in range(1,10))+'};'
        for key, suffix in (('scales','Scale'), ('heights','HeightOffsetKm'), ('thicknesses','Thickness')))
    code = coords + arrays + '''
int region=clamp((int)floor(anchor.b*9),0,8);
float base=lerp(RegionBaseMinKm,RegionBaseMaxKm,m.g)+heights[region];
float thickness=max(.1,lerp(RegionThicknessMinKm,RegionThicknessMaxKm,m.b)*thicknesses[region]);
float normalized=(Altitude*.00001-base)/thickness;
float feather=clamp(RegionHeightFeatherKm/thickness,.005,.45);
float vertical=smoothstep(0,feather,normalized)*(1-smoothstep(1-feather,1,normalized));
float cover=smoothstep(RegionThreshold,RegionThreshold+max(RegionEdgeSoftness,.01),m.r);
float inside=all(uv>=0)&&all(uv<=1)?1:0;
float scale=max(.05,lerp(RegionScaleMin,RegionScaleMax,m.a)*scales[region]);
float regional=enabled*(1-farBlend);
return float4(lerp(1,cover*vertical*inside*RegionDensityMultiplier,regional),lerp(OriginalAltitude,normalized,regional*cover*inside),
              lerp(1,scale,regional),cover);
'''
    sources = dict(Position=position, Center=center, Altitude=(altitude,'Altitude'),
        OriginalAltitude=(altitude,'NormAltitudeInLayer'), **textures, **controls)
    data = _custom(mat, 'Generated region coverage, altitude, thickness and local scale', code, sources,
        unreal.CustomMaterialOutputType.CMOT_FLOAT4, -4900, 3800)
    outputs = {}
    for i, channel in enumerate(('r','g','b')):
        mask = bake.expression(mat, unreal.MaterialExpressionComponentMask, -4500, 3800+i*170,
            r=channel=='r', g=channel=='g', b=channel=='b', a=False)
        mel.connect_material_expressions(data,'',mask,'')
        outputs[channel] = mask
    warp_sources = dict(Position=position, Center=center, **textures, Scale=outputs['b'],
        **{k:controls[k] for k in ('RegionEnabled','RegionDomainKm','RegionRotationDegrees','RegionFarPreserveStartKm','RegionFarPreserveEndKm')})
    warp = _custom(mat, 'Scale noise around each region center; leave height independent', coords+'''
float2 origin=(anchor.rg-.5)*domain;
float2 scaled=(local-origin)/max(Scale,.05)+origin;
float2 worldXY=float2(cs*scaled.x-sn*scaled.y,sn*scaled.x+cs*scaled.y)+Center.xy;
return lerp(Position,float3(worldXY,Position.z),enabled*(1-farBlend));
''', warp_sources, unreal.CustomMaterialOutputType.CMOT_FLOAT3, -4400, 4400)
    # Change only coordinates of the three existing volume-noise octaves.
    by_name = {r['name']:r for r in graph['nodes']}
    for name in ('MaterialExpressionDivide_2','MaterialExpressionDivide_10','MaterialExpressionDivide_0'):
        assert mel.connect_material_expressions(warp,'',unreal.find_object(None,by_name[name]['object_path']),'A')
    # Keep the source vertical profile, remapped into each region's height interval.
    for row in graph['nodes']:
        if row['class'] == 'MaterialExpressionCloudSampleAttribute':
            for out in row['outputs']:
                if out['name'] == 'NormAltitudeInLayer':
                    for link in out['connected_to']:
                        assert mel.connect_material_expressions(outputs['g'],'',unreal.find_object(None,link['object_path']),link['input'])
    roots = {r['property']:r for r in graph['material_properties'] if r['connected']}
    density = roots['MP_SubsurfaceColor']
    mul = bake.expression(mat, unreal.MaterialExpressionMultiply, 2600, 600)
    mel.connect_material_expressions(unreal.find_object(None,density['object_path']),density.get('output',''),mul,'A')
    mel.connect_material_expressions(outputs['r'],'',mul,'B')
    assert mel.connect_material_property(mul,'',unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    assert mel.connect_material_expressions(mul,'',unreal.find_object(None,roots['MP_EmissiveColor']['object_path']),'A')
    mel.layout_material_expressions(mat)
    mel.recompile_material(mat)
    return dict(parameters=defaults, region_count=9)
