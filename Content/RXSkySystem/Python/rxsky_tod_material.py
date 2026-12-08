"""Author an owned RX cloud material lit by the native preview atmosphere.

create() leaves the new material unsaved. The caller assigns instances, sets
their textures/parameters, validates the result and saves only owned assets.
"""
import unreal


SOURCE = "/Game/RXSkySystem/Materials/M_RXSky_Clouds"
TARGET = "/Game/RXSkySystem/Baking/Materials/M_RXSkyBaking_CloudsNativeEnvironment"


def _expression(material, cls, x, y, **properties):
    node = unreal.MaterialEditingLibrary.create_material_expression(material, cls, x, y)
    if not node:
        raise RuntimeError("Could not create " + cls.__name__)
    for name, value in properties.items():
        node.set_editor_property(name, value)
    return node


def _connect(source, target, pin, output=""):
    if not unreal.MaterialEditingLibrary.connect_material_expressions(source, output, target, pin):
        raise RuntimeError("Could not connect native material input: " + pin)


def _append_inputs(custom, names):
    inputs = list(custom.get_editor_property("inputs"))
    existing = {str(item.get_editor_property("input_name")) for item in inputs}
    if existing.intersection(names):
        raise RuntimeError("Native environment inputs already exist")
    for name in names:
        item = unreal.CustomInput()
        item.set_editor_property("input_name", name)
        inputs.append(item)
    # Preserve every existing CustomInput struct, including its expression link.
    custom.set_editor_property("inputs", inputs)


def _world_position_input(node):
    # The UE 5.6 pin label varies with WorldPositionOriginType. Discover it
    # through the public material API instead of assuming a display name.
    names = unreal.MaterialEditingLibrary.get_material_expression_input_names(node)
    matches = [str(name) for name in names
               if "worldposition" in str(name).replace(" ", "").lower()]
    if len(matches) != 1:
        raise RuntimeError("Unexpected atmosphere position inputs: " + repr(names))
    return matches[0]


def _native_code(original):
    begin = "// PAINTERLY_MASS:"
    end = "float coverage=saturate(p.a);"
    cut = "float ambientShape="
    light = "float3 worldLight=normalize(LightDirection.xyz+float3(0,0,1e-8));"
    for marker in (begin, end, cut, light, "float meanTransport="):
        if original.count(marker) != 1:
            raise RuntimeError("Source cloud shader changed at marker: " + marker)
    if not original.index(begin) < original.index(end) < original.index(cut):
        raise RuntimeError("Unexpected source shader section order")
    prefix = original[:original.index(begin)] + """
// The native directional bake stores transport * 4; Positive.a is coverage.
// Negative.a is the horizon transport mean and must be decoded with its RGB.
p.rgb *= 0.25;
n *= 0.25;
""" + original[original.index(end):original.index(cut)]
    prefix = prefix.replace(light,
        "float3 worldLight=normalize(NativeSunDirection.xyz+float3(0,0,1e-8));")
    return prefix + """
// The capture already contains isotropic 1/(4*pi) and two scattering octaves.
// Use the normalized HG ratio, not another 1/(4*pi), and add no extra scatter.
// This is an approximation: the bake does not retain separate octave weights.
float mu=clamp(dot(view,worldLight),-1,1);
float g=clamp(ForwardAnisotropy,-.95,.95);
float hg=(1-g*g)/pow(max(1+g*g-2*g*mu,.0001),1.5);
float g2=.4;
float hg2=(1-g2*g2)/pow(max(1+g2*g2-2*g2*mu,.0001),1.5);
float phaseRatio=lerp(hg,hg2,.65);
// NativeSunIlluminance is already linear RGB illuminance in lux after
// atmospheric transmittance. Do not multiply legacy LightIntensity/LightColor.
float3 direct=max(shade,0)*max(NativeTransportScale,0)
    *max(NativeSunIlluminance.rgb,0)*phaseRatio;
// UpdateSky already interpolates these values across the five TOD phases.
// .12 is the calibrated reference: SkyIntensity .15 * DayCloudAmbientLevel .8.
float ambientLevel=max(AmbientStrength,0)/.12;
float night=1-smoothstep(-12,2,SunElevationDeg);
float ambientShape=lerp(1,lerp(.3,1,saturate(meanTransport/max(coverage,.04)*12)),night);
float3 ambient=coverage*max(NativeAmbientColor.rgb,0)*max(NativeAmbientScale,0)
    *max(AmbientColor.rgb,0)*ambientLevel*ambientShape;
// Relight the same directional transport with the actual native moon (index 1).
// This adds shaped moonlight, not a constant white night emission.
float3 moonWorld=normalize(NativeMoonDirection.xyz+float3(0,0,1e-8));
float3 ml=float3(cs*moonWorld.x+sn*moonWorld.y,-sn*moonWorld.x+cs*moonWorld.y,moonWorld.z);
float moonEl=degrees(asin(clamp(ml.z,-1,1)));
float moonSector=dot(ml.xy,ml.xy)<1e-12?0:frac(atan2(ml.y,ml.x)/6.28318530718+1)*4;
int mi=(int)floor(moonSector),mj=(mi+1)%4;
float mw=frac(moonSector);mw=mw*mw*(3-2*mw);
float moonMid=lerp(ring[mi],ring[mj],mw);
float moonShade=moonEl>=20?lerp(moonMid,p.b,saturate((moonEl-20)/70))
    :lerp(n.a,moonMid,saturate(moonEl/20));
float moonMu=clamp(dot(view,moonWorld),-1,1);
float moonG=.35;
float moonPhase=(1-moonG*moonG)/pow(max(1+moonG*moonG-2*moonG*moonMu,.0001),1.5);
float3 moon=max(moonShade,0)*gate*max(NativeMoonIlluminance.rgb,0)
    *max(NativeTransportScale,0)*moonPhase*smoothstep(-4,2,moonEl);
float3 cloud=direct+ambient+moon;
float3 integrated=cloud*saturate(NativeAerial.a)+max(NativeAerial.rgb,0)*coverage;
return float4(max(integrated,0)*horizonFade,coverage*horizonFade);
"""


def create():
    """Duplicate the original shader and add native lighting; return its path.

    Does not save assets, assign a preview instance or touch the original graph.
    Raises before duplication if the required installed-engine APIs are absent.
    """
    required = (
        "MaterialExpressionSkyAtmosphereLightIlluminance",
        "MaterialExpressionSkyAtmosphereLightDirection",
        "MaterialExpressionSkyAtmosphereAerialPerspective",
        "MaterialExpressionCameraPositionWS", "MaterialExpressionCameraVectorWS",
    )
    for name in required:
        if not hasattr(unreal, name):
            raise RuntimeError("Required UE 5.6 native node unavailable: " + name)
    library = unreal.EditorAssetLibrary
    if library.does_asset_exist(TARGET):
        raise RuntimeError("Inspect the existing native environment material before recreating it")
    source = unreal.load_asset(SOURCE)
    if not isinstance(source, unreal.Material):
        raise RuntimeError("Missing source RX cloud material")
    source_custom = unreal.find_object(None, source.get_path_name() + ":MaterialExpressionCustom_0")
    if not isinstance(source_custom, unreal.MaterialExpressionCustom):
        raise RuntimeError("Source RX root custom node was not found")
    code = _native_code(str(source_custom.get_editor_property("code")))
    material = library.duplicate_asset(SOURCE, TARGET)
    if not material or material.get_path_name().split(".", 1)[0] != TARGET:
        raise RuntimeError("Could not duplicate the owned native environment material")
    custom = unreal.find_object(None, material.get_path_name() + ":MaterialExpressionCustom_0")
    if not isinstance(custom, unreal.MaterialExpressionCustom):
        raise RuntimeError("Duplicated custom node was not found")
    _append_inputs(custom, ("NativeSunIlluminance", "NativeSunDirection", "NativeAerial",
                            "NativeAmbientColor", "NativeAmbientScale", "NativeTransportScale"))
    custom.set_editor_property("code", code)
    custom.set_editor_property("description", "RX transport in the native SkyAtmosphere environment")

    camera = _expression(material, unreal.MaterialExpressionCameraPositionWS, -1600, 2100)
    vector = _expression(material, unreal.MaterialExpressionCameraVectorWS, -1600, 2300)
    altitude = _expression(material, unreal.MaterialExpressionScalarParameter, -1600, 2500,
        parameter_name="NativeCloudAltitudeKm", default_value=.85, group="Native Environment")
    position = _expression(material, unreal.MaterialExpressionCustom, -1200, 2200,
        description="Approximate cloud depth for atmospheric lighting and aerial perspective",
        inputs=[],
        output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        code="float3 d=normalize(-CameraVector); "
             "float distance=clamp((AltitudeKm*100000-Camera.z)/max(d.z,.03),0,3000000); "
             "return Camera+d*distance;")
    _append_inputs(position, ("Camera", "CameraVector", "AltitudeKm"))
    _connect(camera, position, "Camera")
    _connect(vector, position, "CameraVector")
    _connect(altitude, position, "AltitudeKm")

    # UE 5.6 MaterialTemplate.ush:2259 returns outer-space illuminance times
    # transmittance at this position; HLSLMaterialTranslator.cpp:12503 returns
    # AerialPerspective as float4 (RGB scattering, A transmittance).
    illuminance = _expression(material, unreal.MaterialExpressionSkyAtmosphereLightIlluminance,
        -800, 2100, light_index=0)
    direction = _expression(material, unreal.MaterialExpressionSkyAtmosphereLightDirection,
        -800, 2350, light_index=0)
    aerial = _expression(material, unreal.MaterialExpressionSkyAtmosphereAerialPerspective, -800, 2550)
    _connect(position, illuminance, _world_position_input(illuminance))
    _connect(position, aerial, _world_position_input(aerial))
    _connect(illuminance, custom, "NativeSunIlluminance")
    _connect(direction, custom, "NativeSunDirection")
    _connect(aerial, custom, "NativeAerial")

    ambient = _expression(material, unreal.MaterialExpressionVectorParameter, -800, 2800,
        parameter_name="NativeAmbientColor",
        default_value=unreal.LinearColor(.024171, .038339, .065459, 1), group="Native Environment")
    ambient_scale = _expression(material, unreal.MaterialExpressionScalarParameter, -800, 3000,
        parameter_name="NativeAmbientScale", default_value=1.0, group="Native Environment")
    transport_scale = _expression(material, unreal.MaterialExpressionScalarParameter, -800, 3200,
        parameter_name="NativeTransportScale", default_value=1.0, group="Native Environment")
    _connect(ambient, custom, "NativeAmbientColor")
    _connect(ambient_scale, custom, "NativeAmbientScale")
    _connect(transport_scale, custom, "NativeTransportScale")
    return update()


def update():
    """Update only the owned parent, preserving textures and graph inputs."""
    material = unreal.load_asset(TARGET)
    source = unreal.load_asset(SOURCE)
    if not isinstance(material, unreal.Material) or not isinstance(source, unreal.Material):
        raise RuntimeError("Both the owned and original RX parent materials must exist")
    custom = unreal.find_object(None, material.get_path_name() + ":MaterialExpressionCustom_0")
    original = unreal.find_object(None, source.get_path_name() + ":MaterialExpressionCustom_0")
    names = {str(i.get_editor_property("input_name")) for i in custom.get_editor_property("inputs")}
    expected = {"NativeSunIlluminance", "NativeSunDirection", "NativeAerial"}
    if not expected.issubset(names):
        raise RuntimeError("Inspect the owned native material before updating its layout")
    moon_names = {"NativeMoonIlluminance", "NativeMoonDirection"}
    if names.intersection(moon_names) and not moon_names.issubset(names):
        raise RuntimeError("Partial moon input layout; inspect before retrying")
    if not moon_names.issubset(names):
        _append_inputs(custom, ("NativeMoonIlluminance", "NativeMoonDirection"))
        position = unreal.find_object(None, material.get_path_name() + ":MaterialExpressionCustom_1")
        if not isinstance(position, unreal.MaterialExpressionCustom):
            raise RuntimeError("Missing owned cloud world-position expression")
        moon_illuminance = _expression(material, unreal.MaterialExpressionSkyAtmosphereLightIlluminance,
            -400, 3500, light_index=1)
        moon_direction = _expression(material, unreal.MaterialExpressionSkyAtmosphereLightDirection,
            -400, 3750, light_index=1)
        _connect(position, moon_illuminance, _world_position_input(moon_illuminance))
        _connect(moon_illuminance, custom, "NativeMoonIlluminance")
        _connect(moon_direction, custom, "NativeMoonDirection")
    custom.set_editor_property("code", _native_code(str(original.get_editor_property("code"))))
    # NativeAerial is evaluated at the cloud layer, not at the distant dome mesh.
    material.set_editor_property("use_translucency_vertex_fog", False)
    unreal.MaterialEditingLibrary.recompile_material(material)
    return material.get_path_name()
