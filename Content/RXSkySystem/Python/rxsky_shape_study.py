"""Editor-only, native volume shape study. Import has no editor side effects.

SunshineClouds2's separation of height, displacement and subtractive detail
inspired this experiment; no Godot shader, renderer or asset is imported.
The owned baseline functions and final cleanup/bake contract stay intact.
"""
import math
import unreal
import rxsky_baking as bake
from rxsky_regions import _custom

ROOT = bake.ROOT
PARENT = ROOT + '/Materials/M_RXSkyBaking_ShapeStudy'
BASELINE = ROOT + '/Materials/MI_RXSkyBaking_NativeBaseline'
PROFILE = ROOT + '/Materials/MI_RXSkyBaking_ShapeProfile'
INSTANCE = ROOT + '/Materials/MI_RXSkyBaking_ShapeStudy'
FIELD = ROOT + '/Textures/T_RXSkyBaking_ShapeRegions'
GENERATOR = ROOT + '/Materials/M_RXSkyBaking_ShapeRegions'

# One inexpensive 1K control field, generated once on the GPU. RGBA encodes
# clearance, X flow, growth and Y flow. This is data, not a baked cloud image.
FIELD_CODE = r'''
struct FieldNoise {
    float hash(float2 p, float seed) {
        float3 q=frac(float3(p.x,p.y,p.x)*float3(.1031,.11369,.13787)+seed*.017);
        q+=dot(q,q.yzx+19.19);
        return frac((q.x+q.y)*q.z);
    }
    float value(float2 p,float seed) {
        float2 i=floor(p), f=frac(p); f=f*f*f*(f*(f*6-15)+10);
        return lerp(lerp(hash(i,seed),hash(i+float2(1,0),seed),f.x),
                    lerp(hash(i+float2(0,1),seed),hash(i+1,seed),f.x),f.y);
    }
};
FieldNoise n;
float4 broad=float4(n.value(UV*11,137),n.value(UV*13,149),
                    n.value(UV*9,163),n.value(UV*13,179));
float4 local=float4(n.value(UV*31,191),n.value(UV*29,211),
                    n.value(UV*27,223),n.value(UV*29,241));
return saturate(broad*.35+local*.65);
'''

COORD_CODE = r'''
float2 delta=(P.xy-Origin.xy)*.00001;
float influence=saturate(Enabled)*(1-smoothstep(max(FarStart,0),max(FarEnd,FarStart+.1),length(delta)));
float2 uv=delta/max(Domain,1)+.5;
float4 region=Texture2DSampleLevel(Regions,RegionsSampler,saturate(uv),0);
float variation=saturate(HeightVariation)*influence;
float growth=lerp(clamp(HeightMin,.35,2),clamp(HeightMax,.35,2),region.b);
float base=(region.r-.5)*clamp(BaseVariation,0,.2);
// Monotone endpoint-preserving remap: no sliced density at the shell limits.
float h0=saturate(H-base*4*H*(1-H));
float hProfile=h0/max(h0+growth*(1-h0),.0001);
float h=lerp(H,pow(hProfile,lerp(.8,1.25,region.a)),variation);
float3 q=P;
// Bounded displacement: never divide absolute position by a varying scale.
q.xy+=(region.ga-.5)*2*clamp(RegionalWarp,0,1.5)*100000*influence;
q.z+=(h-H)*max(ShellKm,.01)*100000;
float3 t=(q-Origin.xyz)*(.00001*6.2831853/max(CurlScale,.5))+float3(1.13,2.71,4.07);
// Analytic curl of a smooth vector potential; no extra volume texture fetch.
float3 curl=float3(
 sin(t.x+.4)*cos(t.y+.8)-cos(t.z+.9)*sin(t.x+.2),
 sin(t.y+.7)*cos(t.z+.3)-cos(t.x+.4)*sin(t.y+.8),
 sin(t.z+.9)*cos(t.x+.2)-cos(t.y+.7)*sin(t.z+.3));
float heightWeight=lerp(.2,1,smoothstep(.08,.72,saturate(H)));
q+=curl*float3(1,1,.25)*clamp(CurlKm,0,.4)*100000*heightWeight*influence;
float shear=clamp(ShearKm,0,.6)*100000*pow(1-saturate(H),2)*influence;
q.xy+=float2(.8,.6)*shear;
return float4(q,h);
'''

MEDIUM_CODE = r'''
float distanceKm=length((P.xy-Origin.xy)*.00001);
float influence=saturate(Enabled)*(1-smoothstep(max(FarStart,0),max(FarEnd,FarStart+.1),distanceKm));
float4 region=Texture2DSampleLevel(Regions,RegionsSampler,
 saturate((P.xy-Origin.xy)*.00001/max(Domain,1)+.5),0);
float3 uv=Q*.00001/max(MediumScale,.1)+float3(.317,.619,.113);
float n=Texture3DSampleLevel(Noise,NoiseSampler,uv,0).b;
float retain=smoothstep(clamp(Cutoff,0,.8),clamp(Cutoff,0,.8)+max(Softness,.05),n);
float carve=lerp(1,retain,saturate(MediumStrength)*influence);
float support=smoothstep(.12,.58,region.r);
float clearance=lerp(1,support,saturate(Clearance)*influence);
// Multiplicative erosion cannot add isolated positive density in empty sky.
return E*carve*clearance;
'''

# name, default, artist group. Distance/lighting inputs stay the baseline's.
CONTROLS = (
 ('Shape Enabled',1,'10 Shape / Region'),
 ('Region Domain Km',96,'10 Shape / Region'),
 ('Region Warp Km',.4,'10 Shape / Region'),
 ('Region Clearance',.25,'10 Shape / Region'),
 ('Shape Far Preserve Start Km',12,'10 Shape / Region'),
 ('Shape Far Preserve End Km',22,'10 Shape / Region'),
 ('Height Variation',.8,'11 Shape / Height'),
 ('Height Minimum',.55,'11 Shape / Height'),
 ('Height Maximum',1.6,'11 Shape / Height'),
 ('Base Height Variation',.08,'11 Shape / Height'),
 ('Shape Shell Thickness Km',.7,'11 Shape / Height'),
 ('Curl Strength Km',.18,'12 Shape / Flow'),
 ('Curl Scale Km',1.8,'12 Shape / Flow'),
 ('Wind Shear Km',.12,'12 Shape / Flow'),
 ('Medium Shape Strength',.65,'13 Shape / Medium Detail'),
 ('Medium Scale Km',.65,'13 Shape / Medium Detail'),
 ('Medium Cutoff',.32,'13 Shape / Medium Detail'),
 ('Medium Softness',.3,'13 Shape / Medium Detail'),
)


def _duplicate(source, target):
    if unreal.EditorAssetLibrary.does_asset_exist(target):
        raise RuntimeError('Existing study asset; inspect instead of overwriting: '+target)
    value = unreal.EditorAssetLibrary.duplicate_asset(source, target)
    if not value:
        raise RuntimeError('Could not duplicate: '+target)
    return value


def create_field():
    """Create the deterministic generator first; finish_field runs after compile."""
    if unreal.EditorAssetLibrary.does_asset_exist(GENERATOR):
        raise RuntimeError('Shape region generator already exists.')
    mat = bake.material_custom(GENERATOR, FIELD_CODE, {'UV':('uv',None)})
    bake.save(mat)
    return mat.get_path_name()


def finish_field():
    bake.require_bake_map()
    if unreal.EditorAssetLibrary.does_asset_exist(FIELD):
        raise RuntimeError('Shape region field already exists.')
    rt = unreal.RenderingLibrary.create_render_target2d(bake.world(),1024,1024,
        unreal.TextureRenderTargetFormat.RTF_RGBA16F,unreal.LinearColor(0,0,0,1),False)
    unreal.RenderingLibrary.clear_render_target2d(bake.world(),rt,unreal.LinearColor(0,0,0,1))
    unreal.RenderingLibrary.draw_material_to_render_target(bake.world(),rt,unreal.load_asset(GENERATOR))
    samples=[]
    for x,y in ((100,100),(300,700),(511,511),(700,300),(900,900)):
        c=unreal.RenderingLibrary.read_render_target_raw_pixel(bake.world(),rt,x,y,normalize=False)
        samples.append([c.r,c.g,c.b,c.a])
    if not all(.01 < v < .99 for c in samples for v in c):
        raise RuntimeError('Control field is blank or invalid: '+str(samples))
    tex=unreal.RenderingLibrary.render_target_create_static_texture2d_editor_only(rt,FIELD,
        unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,
        unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    if not tex or tex.get_path_name().split('.')[0] != FIELD:
        raise RuntimeError('Control field creation failed.')
    for name,value in (('srgb',False),('compression_no_alpha',False),('never_stream',True),
                       ('address_x',unreal.TextureAddress.TA_CLAMP),('address_y',unreal.TextureAddress.TA_CLAMP)):
        tex.set_editor_property(name,value)
    unreal.EditorAssetLibrary.set_metadata_tag(tex,'RXSkyBaking.ShapeField',
        '1K linear RGBA: R clearance, G X flow, B height, A Y flow/profile; fixed seeds 137-241; 96 km domain')
    bake.save(tex)
    return {'texture':tex.get_path_name(),'samples':samples}


def build():
    """Duplicate approved native graph and add shared deformation before cleanup."""
    bake.require_bake_map()
    tex=unreal.load_asset(FIELD)
    if not tex:
        raise RuntimeError('Generate and validate the owned region field first.')
    mat=_duplicate(ROOT+'/Materials/M_RXSkyBaking_NativeBaseline',PARENT)
    mel=unreal.MaterialEditingLibrary
    def node(name):
        n=unreal.find_object(None,mat.get_path_name()+':'+name)
        if not n:
            raise RuntimeError('Missing baseline node: '+name)
        return n
    wp=node('MaterialExpressionWorldPosition_0')
    attr=node('MaterialExpressionCloudSampleAttribute_0')
    cons=node('MaterialExpressionMaterialFunctionCall_0')
    ext=node('MaterialExpressionMaterialFunctionCall_1')
    distance=node('MaterialExpressionCustom_1')
    clean=node('MaterialExpressionCustom_2')
    controls={name:bake.expression(mat,unreal.MaterialExpressionScalarParameter,-2400,900+i*140,
        parameter_name=name,default_value=value,group=group) for i,(name,value,group) in enumerate(CONTROLS)}
    origin=bake.expression(mat,unreal.MaterialExpressionVectorParameter,-2800,0,
        parameter_name='Shape Origin Cm',default_value=unreal.LinearColor(30144,-12614,0,0),
        group='10 Shape / Region',desc='Fixed bake origin; shared by all capture faces and lighting passes.')
    field=bake.expression(mat,unreal.MaterialExpressionTextureObjectParameter,-2800,200,
        parameter_name='Shape Regions',texture=tex,group='10 Shape / Region',
        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    shared={'P':wp,'Origin':origin,'Regions':field,'Enabled':controls['Shape Enabled'],
        'Domain':controls['Region Domain Km'],'FarStart':controls['Shape Far Preserve Start Km'],
        'FarEnd':controls['Shape Far Preserve End Km']}
    coord=_custom(mat,'Shared regional height and bounded curl coordinates',COORD_CODE,
        {**shared,'H':(attr,'NormAltitudeInLayer'),**{key:controls[name] for key,name in (
         ('HeightVariation','Height Variation'),('HeightMin','Height Minimum'),('HeightMax','Height Maximum'),
         ('BaseVariation','Base Height Variation'),('ShellKm','Shape Shell Thickness Km'),
         ('RegionalWarp','Region Warp Km'),('CurlKm','Curl Strength Km'),('CurlScale','Curl Scale Km'),
         ('ShearKm','Wind Shear Km'))}},unreal.CustomMaterialOutputType.CMOT_FLOAT4,-1400,300)
    position=bake.expression(mat,unreal.MaterialExpressionComponentMask,-1100,300,r=True,g=True,b=True,a=False)
    height=bake.expression(mat,unreal.MaterialExpressionComponentMask,-1100,500,r=False,g=False,b=False,a=True)
    for n in (position,height):
        assert mel.connect_material_expressions(coord,'',n,'')
    for n in (cons,ext):
        assert mel.connect_material_expressions(position,'',n,'Sample Position')
    assert mel.connect_material_expressions(height,'',cons,'NormAltitudeInLayer')
    assert mel.connect_material_expressions(height,'',clean,'H')
    noise=bake.expression(mat,unreal.MaterialExpressionTextureObjectParameter,-800,1100,
        parameter_name='Medium Noise',texture=unreal.load_asset(ROOT+'/ReferenceUDS/Textures/3D_Clouds/3D_Cells_64_Voxels'),
        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,group='13 Shape / Medium Detail')
    medium=_custom(mat,'Medium lobes erode existing bodies before distance fade and cleanup',MEDIUM_CODE,
        {**shared,'Q':position,'E':(ext,'Extinction'),'Noise':noise,**{key:controls[name] for key,name in (
         ('MediumStrength','Medium Shape Strength'),('MediumScale','Medium Scale Km'),
         ('Cutoff','Medium Cutoff'),('Softness','Medium Softness'),('Clearance','Region Clearance'))}},
        unreal.CustomMaterialOutputType.CMOT_FLOAT1,0,-700)
    assert mel.connect_material_expressions(medium,'',distance,'E')
    mel.recompile_material(mat)
    bake.save(mat)
    for path,is_profile in ((PROFILE,True),(INSTANCE,False)):
        mi=_duplicate(BASELINE,path)
        mel.set_material_instance_parent(mi,mat)
        settings={name:value for name,value,_ in CONTROLS}
        if is_profile:
            settings.update({'Curl Strength Km':0,'Wind Shear Km':0,'Medium Shape Strength':0})
        for name,value in settings.items():
            mel.set_material_instance_scalar_parameter_value(mi,name,value)
            actual=mel.get_material_instance_scalar_parameter_value(mi,name)
            if not math.isclose(actual,value,rel_tol=1e-6,abs_tol=1e-6):
                raise RuntimeError('Shape parameter readback failed: '+name)
        mel.update_material_instance(mi)
        bake.save(mi)
    return {'parent':PARENT,'profile':PROFILE,'study':INSTANCE,'controls':settings}


def apply(which='study', save_level=False):
    """Select an owned candidate without switching maps or changing lighting."""
    bake.require_bake_map()
    paths={'baseline':BASELINE,'profile':PROFILE,'study':INSTANCE}
    path=paths[which]
    mi=unreal.load_asset(path)
    if not mi:
        raise RuntimeError('Missing candidate: '+path)
    actor=bake.cloud_actor()
    cloud=actor.get_component_by_class(unreal.VolumetricCloudComponent)
    if which != 'baseline':
        # Keep vertical erosion in step when the artist changes shell thickness.
        mel=unreal.MaterialEditingLibrary
        mel.set_material_instance_scalar_parameter_value(mi,'Shape Shell Thickness Km',
            cloud.get_editor_property('layer_height'))
        mel.update_material_instance(mi)
    actor.modify()
    cloud.modify()
    cloud.set_material(mi)
    if save_level:
        if which != 'baseline' and not bake.save(mi):
            raise RuntimeError('Could not save the synchronized shape instance.')
        if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
            raise RuntimeError('Could not save the owned baking level.')
    return {'material':mi.get_path_name(),'saved':bool(save_level)}
