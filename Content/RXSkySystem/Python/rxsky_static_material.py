"""Independent single-texture static clouds for the owned RX preview.

RGB stores three normalized directional lighting masks; A is coverage.
SkyAtmosphere supplies light colour and aerial perspective. Runtime assets use
only engine expressions; this module is an editor authoring tool.
"""
import json
import unreal
import rxsky_baking as bake
import rxsky_tod_material as native

TARGET = bake.ROOT + "/Materials/M_RXSkyBaking_StaticClouds"
SHADOW = bake.ROOT + "/Materials/M_RXSkyBaking_StaticShadow"

LIGHT_CODE = r"""
// Single BC7 sample. Lighting is unassociated; coverage is applied only once.
float4 packed;
if(ForceLOD<0) packed=Texture2DSample(StaticClouds,StaticCloudsSampler,uv);
else packed=Texture2DSampleLevel(StaticClouds,StaticCloudsSampler,uv,ForceLOD);
float coverage=saturate(packed.a);
float3 masks=pow(saturate(packed.rgb),1.0/.75);
float3 sun=normalize(NativeSunDirection.xyz+float3(0,0,1e-8));
float3 moon=normalize(NativeMoonDirection.xyz+float3(0,0,1e-8));
// Three inclined capture axes at azimuth 0,120,240 and elevation atan(.5).
// Inverse tripod coordinates: a capture axis selects its own mask, zenith
// selects their mean. Clamped weights stay continuous below the capture ring.
float3 lightMasks[2];
float3 lights[2]={sun,moon};
for(int i=0;i<2;i++){
    float3 l=lights[i];
    l.xy=float2(cs*l.x+sn*l.y,-sn*l.x+cs*l.y);
    float3 w=l.z/.4472135955/3.0
        +(2.0/3.0)/.894427191*float3(l.x,-.5*l.x+.866025404*l.y,-.5*l.x-.866025404*l.y);
    w=max(w,0);
    w/=max(w.x+w.y+w.z,.00001);
    lightMasks[i]=w;
}
float sunMask=pow(saturate(dot(masks,lightMasks[0])),max(StaticContrast,.1));
float moonMask=pow(saturate(dot(masks,lightMasks[1])),max(StaticContrast,.1));
float meanMask=dot(masks,float3(1.0/3.0,1.0/3.0,1.0/3.0));
float ambientLevel=max(AmbientStrength,0)/.12;
float3 shadow=max(AmbientColor.rgb,0)*max(NativeAmbientColor.rgb,0)
    *max(NativeAmbientScale,0)*ambientLevel*max(StaticShadowTint.rgb,0)
    *max(StaticShadowScale,0)*lerp(.35,1,sqrt(saturate(meanMask)));
// Separate light/shadow colours retain editable TOD control. The normalized
// mask sets the mixture, while the capture scale restores its radiance range.
float sunFacing=pow(saturate(dot(view,sun)),8);
float shine=1+max(StaticSilverStrength,0)*sunFacing;
float3 sunBright=shadow+max(NativeSunIlluminance.rgb,0)*max(StaticLightTint.rgb,0)
    *max(CaptureScale,0)*max(StaticLightScale,0)*shine;
float3 colour=lerp(shadow,sunBright,sunMask*smoothstep(-.07,.035,sun.z));
float3 moonBright=max(NativeMoonIlluminance.rgb,0)*max(StaticLightTint.rgb,0)
    *max(CaptureScale,0)*max(StaticMoonScale,0);
colour+=moonBright*moonMask*smoothstep(-.07,.035,moon.z);
float3 cloud=colour*coverage*max(StaticBrightness,0);
float3 aerial=cloud*saturate(NativeAerial.a)+max(NativeAerial.rgb,0)*coverage;
float horizonFade=smoothstep(0,.008,view.z);
return float4(max(aerial,0)*horizonFade,coverage*horizonFade);
"""


def _custom(material, code, names, x=0, y=0, output=None):
    node = native._expression(material, unreal.MaterialExpressionCustom, x, y,
        code=code, inputs=[], output_type=output or unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    native._append_inputs(node, names)
    return node


def _parameter(material, custom, name, value, index, group="Static Clouds"):
    if isinstance(value, tuple):
        node = native._expression(material, unreal.MaterialExpressionVectorParameter,
            -1000, index*160, parameter_name=name,
            default_value=unreal.LinearColor(*value), group=group)
    else:
        node = native._expression(material, unreal.MaterialExpressionScalarParameter,
            -1000, index*160, parameter_name=name, default_value=value, group=group)
    native._connect(node, custom, name)
    return node


def create():
    """Create the new parent. Existing parent requires explicit update()."""
    if unreal.EditorAssetLibrary.does_asset_exist(TARGET):
        raise RuntimeError("Static parent already exists; inspect and use update()")
    material = bake.asset(TARGET, unreal.Material, unreal.MaterialFactoryNew)
    _build(material)
    return material.get_path_name()


def _build(material):
    # Copy only the established projection/motion source text; no source asset
    # reference is serialized into this new material.
    source = unreal.load_asset(native.SOURCE)
    original = unreal.find_object(None, source.get_path_name()+":MaterialExpressionCustom_0")
    code = str(original.get_editor_property("code"))
    marker = "float4 p,n;"
    if code.count(marker) != 1:
        raise RuntimeError("RX dome projection contract changed")
    projection = code[:code.index(marker)]
    parameters = {
        "MotionTime":0., "UseLiveTime":1., "PreviewAzimuth":112.4,
        "PreviewElevation":25.4, "PreviewFOV":90., "Aspect":1.7777778,
        "UseDomeView":1., "RotationSpeed":.025, "FlowSpeed":.025,
        "EvolutionStrength":.65, "ForceLOD":-1.,
        "AmbientStrength":.12, "AmbientColor":(1.,1.,1.,1.),
        "NativeAmbientColor":(.045,.049,.065459,1.), "NativeAmbientScale":4.5,
        "StaticLightTint":(1.,1.,1.,1.), "StaticShadowTint":(1.,1.,1.,1.),
        "StaticLightScale":2.2, "StaticShadowScale":1., "StaticMoonScale":2.2,
        "StaticContrast":1., "StaticSilverStrength":1.2,
        "StaticBrightness":1., "CaptureScale":.04,
    }
    names = list(parameters)+["UV","Clock","ViewVector","StaticClouds",
        "NativeSunIlluminance","NativeSunDirection","NativeMoonIlluminance",
        "NativeMoonDirection","NativeAerial"]
    unreal.MaterialEditingLibrary.delete_all_material_expressions(material)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    # The atmosphere owns the opaque sky background; this is a translucent layer.
    material.set_editor_property("is_sky", False)
    material.set_editor_property("use_translucency_vertex_fog", False)
    custom = _custom(material, projection+LIGHT_CODE, names)
    custom.set_editor_property("description", "RX single BC7 tripod cloud lighting and native atmosphere")
    for index,(name,value) in enumerate(parameters.items()):
        _parameter(material,custom,name,value,index)
    for name,cls in (("UV",unreal.MaterialExpressionTextureCoordinate),
                     ("Clock",unreal.MaterialExpressionTime),
                     ("ViewVector",unreal.MaterialExpressionCameraVectorWS)):
        node=native._expression(material,cls,-600,-400)
        native._connect(node,custom,name)
    texture=native._expression(material,unreal.MaterialExpressionTextureObjectParameter,-600,-600,
        parameter_name="StaticClouds", texture=unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture"),
        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    native._connect(texture,custom,"StaticClouds")
    unreal.EditorAssetLibrary.set_metadata_tag(material,"RXSky.StaticTextureExpression",texture.get_name())
    position=_custom(material,
        "float3 d=normalize(-CameraVector); float distance=clamp((AltitudeKm*100000-Camera.z)/max(d.z,.03),0,3000000); return Camera+d*distance;",
        ("Camera","CameraVector","AltitudeKm"),-600,5200,unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    for name,cls in (("Camera",unreal.MaterialExpressionCameraPositionWS),
                     ("CameraVector",unreal.MaterialExpressionCameraVectorWS)):
        native._connect(native._expression(material,cls,-1000,5200),position,name)
    altitude=native._expression(material,unreal.MaterialExpressionScalarParameter,-1000,5500,
        parameter_name="NativeCloudAltitudeKm",default_value=.85,group="Native Environment")
    native._connect(altitude,position,"AltitudeKm")
    for index,label in ((0,"Sun"),(1,"Moon")):
        illumination=native._expression(material,unreal.MaterialExpressionSkyAtmosphereLightIlluminance,
            -400,5600+index*500,light_index=index)
        direction=native._expression(material,unreal.MaterialExpressionSkyAtmosphereLightDirection,
            -400,5800+index*500,light_index=index)
        native._connect(position,illumination,native._world_position_input(illumination))
        native._connect(illumination,custom,"Native"+label+"Illuminance")
        native._connect(direction,custom,"Native"+label+"Direction")
    aerial=native._expression(material,unreal.MaterialExpressionSkyAtmosphereAerialPerspective,-400,6700)
    native._connect(position,aerial,native._world_position_input(aerial))
    native._connect(aerial,custom,"NativeAerial")
    rgb=native._expression(material,unreal.MaterialExpressionComponentMask,300,0,r=True,g=True,b=True,a=False)
    alpha=native._expression(material,unreal.MaterialExpressionComponentMask,300,200,r=False,g=False,b=False,a=True)
    native._connect(custom,rgb,""); native._connect(custom,alpha,"")
    assert unreal.MaterialEditingLibrary.connect_material_property(rgb,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    assert unreal.MaterialEditingLibrary.connect_material_property(alpha,"",unreal.MaterialProperty.MP_OPACITY)
    unreal.MaterialEditingLibrary.recompile_material(material)


def update():
    material=unreal.load_asset(TARGET)
    if not isinstance(material,unreal.Material):
        raise RuntimeError("Create the static parent first")
    _build(material)
    return material.get_path_name()


def create_shadow():
    if unreal.EditorAssetLibrary.does_asset_exist(SHADOW):
        return SHADOW
    material=unreal.EditorAssetLibrary.duplicate_asset("/Game/RXSkySystem/Materials/M_RXSky_CloudShadow",SHADOW)
    if not material:
        raise RuntimeError("Could not create the owned static shadow parent")
    custom=unreal.find_object(None,material.get_path_name()+":MaterialExpressionCustom_0")
    custom.set_editor_property("code",str(custom.get_editor_property("code")).replace("Positive","StaticClouds"))
    inputs=list(custom.get_editor_property("inputs"))
    for item in inputs:
        if str(item.get_editor_property("input_name"))=="Positive":
            item.set_editor_property("input_name","StaticClouds")
    custom.set_editor_property("inputs",inputs)
    # The source shadow has exactly one texture object parameter.
    texture=unreal.find_object(None,material.get_path_name()+":MaterialExpressionTextureObjectParameter_0")
    if not isinstance(texture,unreal.MaterialExpressionTextureObjectParameter):
        raise RuntimeError("Inspect owned shadow texture expression")
    texture.set_editor_property("parameter_name","StaticClouds")
    texture.set_editor_property("texture",unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
    unreal.MaterialEditingLibrary.recompile_material(material)
    return material.get_path_name()


def apply(texture_path, capture_scale):
    """Assign both owned preview instances. Does not switch maps or save assets."""
    import rxsky_tod_environment as env
    actor=env._preview() if bake.world().get_path_name().split('.')[0]==bake.PREVIEW_MAP else None
    texture=unreal.load_asset(texture_path)
    if not texture or not texture.get_path_name().startswith(bake.ROOT+"/"):
        raise RuntimeError("An owned packed texture is required")
    if capture_scale<=0:
        raise ValueError("Capture scale must be positive")
    parents={"Clouds":TARGET,"Shadow":create_shadow()}
    for suffix,parent in parents.items():
        parent_asset=unreal.load_asset(parent)
        expression_name=unreal.EditorAssetLibrary.get_metadata_tag(parent_asset,"RXSky.StaticTextureExpression") or "MaterialExpressionTextureObjectParameter_0"
        default_texture=unreal.find_object(None,parent_asset.get_path_name()+":"+expression_name)
        if not isinstance(default_texture,unreal.MaterialExpressionTextureObjectParameter):
            raise RuntimeError("Static texture expression is missing: "+parent)
        default_texture.set_editor_property("texture",texture)
        unreal.MaterialEditingLibrary.recompile_material(parent_asset)
        mi=unreal.load_asset(bake.ROOT+"/Materials/MI_RXSkyBaking_Preview"+suffix)
        unreal.MaterialEditingLibrary.set_material_instance_parent(mi,parent_asset)
        # Remove the former HDR overrides so the active preview no longer loads them.
        mi.set_editor_property("texture_parameter_values",[])
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi,"StaticClouds",texture)
        if suffix=="Clouds":
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi,"CaptureScale",capture_scale)
        unreal.MaterialEditingLibrary.update_material_instance(mi)
    if actor:
        actor.call_method("UpdateSky")
    return {"texture":texture.get_path_name(),"capture_scale":capture_scale,"parents":parents}
