"""Editor-only RXSky 1K cloud baker. All authored assets stay in /Game/RXSkySystem/Baking."""
import json
import math
import sys
import time
from pathlib import Path

import unreal

ROOT = "/Game/RXSkySystem/Baking"
BAKE_MAP = ROOT + "/Maps/L_RXSkyBaking"
PREVIEW_MAP = ROOT + "/Maps/L_RXSkyBaking_Preview"
MATERIAL = ROOT + "/Materials/M_RXSkyBaking_Cloud"
INSTANCE = ROOT + "/Materials/MI_RXSkyBaking_Cloud"
SIZE = 1024
FACES = ((0, 0), (0, 90), (0, 180), (0, -90), (90, 0), (-90, 0))
STATE = {"status": "idle"}
_tick = None
_advancing = False


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def actors():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()


def cloud_actor():
    candidates = [a for a in actors() if a.get_component_by_class(unreal.VolumetricCloudComponent)]
    if len(candidates) != 1:
        raise RuntimeError("Baking level must have exactly one VolumetricCloudComponent.")
    return candidates[0]


def require_bake_map():
    if world().get_path_name().split(".")[0] != BAKE_MAP:
        raise RuntimeError("Open L_RXSkyBaking before running the cloud baker.")


def asset(path, cls, factory):
    if not path.startswith(ROOT + "/"):
        raise ValueError(path)
    found = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if found:
        return found
    folder, name = path.rsplit("/", 1)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory())


def save(obj):
    if not obj.get_path_name().startswith(ROOT + "/"):
        raise ValueError("Refusing to save source asset: " + obj.get_path_name())
    return unreal.EditorAssetLibrary.save_loaded_asset(obj)


def expression(mat, cls, x, y, **props):
    node = unreal.MaterialEditingLibrary.create_material_expression(mat, cls, x, y)
    for key, value in props.items():
        node.set_editor_property(key, value)
    return node


def material_custom(path, code, inputs):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = asset(path, unreal.Material, unreal.MaterialFactoryNew)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    custom = expression(mat, unreal.MaterialExpressionCustom, -350, 0,
                        code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    ci = []
    for name in inputs:
        item = unreal.CustomInput()
        item.set_editor_property("input_name", name)
        ci.append(item)
    custom.set_editor_property("inputs", ci)
    for index, (name, (kind, default)) in enumerate(inputs.items()):
        if kind == "uv":
            node = expression(mat, unreal.MaterialExpressionTextureCoordinate, -800, index * 180)
        elif kind == "cube":
            node = expression(mat, unreal.MaterialExpressionTextureObjectParameter, -800, index * 180,
                              parameter_name=name, texture=default,
                              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        else:
            node = expression(mat, unreal.MaterialExpressionTextureObjectParameter, -800, index * 180,
                              parameter_name=name, texture=default,
                              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        assert unreal.MaterialEditingLibrary.connect_material_expressions(node, "", custom, name)
    assert unreal.MaterialEditingLibrary.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # Canvas AlphaComposite writes destination alpha * (1-opacity).
    # Clear targets to alpha=1 and drive opacity with 1-desired_alpha.
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
    mask = expression(mat, unreal.MaterialExpressionComponentMask, -100, 220, r=False, g=False, b=False, a=True)
    assert unreal.MaterialEditingLibrary.connect_material_expressions(custom, "", mask, "")
    inv = expression(mat, unreal.MaterialExpressionOneMinus, 80, 220)
    unreal.MaterialEditingLibrary.connect_material_expressions(mask, "", inv, "")
    unreal.MaterialEditingLibrary.connect_material_property(inv, "", unreal.MaterialProperty.MP_OPACITY)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    return mat


def setup_capture():
    require_bake_map()
    cloud = cloud_actor()
    cloud.set_actor_label("RXSkyBaking_Cloud — edit MI_RXSkyBaking_Cloud")
    cloud.get_component_by_class(unreal.VolumetricCloudComponent).set_material(unreal.load_asset(INSTANCE))
    cube = asset(ROOT + "/RenderTargets/RT_CloudCube", unreal.TextureRenderTargetCube,
                 unreal.TextureRenderTargetCubeFactoryNew)
    cube.set_editor_property("size_x", SIZE)
    cube.set_editor_property("hdr", True)
    cap = next((a for a in actors() if a.get_actor_label() == "RXSkyBaking_Capture"), None)
    if cap is None:
        cap = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            unreal.SceneCaptureCube, unreal.Vector(30144.592, -12614.359, 53806.682))
        cap.set_actor_label("RXSkyBaking_Capture")
    cc = cap.get_component_by_class(unreal.SceneCaptureComponentCube)
    cc.set_editor_property("texture_target", cube)
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
    flags = []
    for name in ("Fog", "VolumetricFog", "SkyLighting", "Bloom", "EyeAdaptation", "ToneCurve", "ColorGrading"):
        flag = unreal.EngineShowFlagsSetting()
        flag.set_editor_property("show_flag_name", name)
        flag.set_editor_property("enabled", False)
        flags.append(flag)
    flags.extend([unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=True) for n in ("Atmosphere", "Cloud")])
    cc.set_editor_property("show_flag_settings", flags)
    for a in actors():
        if isinstance(a, unreal.StaticMeshActor):
            cc.hide_actor_components(a)
    code = """
float2 q=(UV-.5)*2;
float r=length(q);
if(r>1) return float4(0,0,0,0);
float theta=r*1.570796326795;
float s=sin(theta);
float3 d=float3(-q.y,q.x,0)/max(r,1e-7)*s;
d.z=cos(theta);
float4 c=TextureCubeSampleLevel(Cube,CubeSampler,d,0);
return float4(c.rgb,saturate(1-c.a));
"""
    mat = material_custom(ROOT + "/Materials/M_CubeToPolar", code, {"Cube": ("cube", cube), "UV": ("uv", None)})
    rt = asset(ROOT + "/RenderTargets/RT_PolarProbe", unreal.TextureRenderTarget2D,
               unreal.TextureRenderTargetFactoryNew)
    rt.set_editor_property("size_x", SIZE)
    rt.set_editor_property("size_y", SIZE)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    rt.set_editor_property("clear_color", unreal.LinearColor(0, 0, 0, 0))
    save(cube)
    save(rt)
    return {"capture": cap.get_path_name(), "material": mat.get_path_name(), "target": rt.get_path_name()}


def probe_capture():
    require_bake_map()
    cap = next(a for a in actors() if a.get_actor_label() == "RXSkyBaking_Capture")
    cap.get_component_by_class(unreal.SceneCaptureComponentCube).capture_scene()


def probe_project():
    require_bake_map()
    rt = unreal.load_asset(ROOT + "/RenderTargets/RT_PolarProbe")
    unreal.RenderingLibrary.clear_render_target2d(world(), rt, unreal.LinearColor(0, 0, 0, 1))
    unreal.RenderingLibrary.draw_material_to_render_target(world(), rt, unreal.load_asset(ROOT + "/Materials/M_CubeToPolar"))
    samples = []
    for y in (128, 256, 384, 512, 640, 768, 896):
        for x in (128, 256, 384, 512, 640, 768, 896):
            c = unreal.RenderingLibrary.read_render_target_raw_pixel(world(), rt, x, y, normalize=False)
            samples.append([x, y, c.r, c.g, c.b, c.a])
    return samples


def configure_cloud(graph):
    """One-time graph adaptation on the copied material; native parameters only."""
    mat = unreal.load_asset(MATERIAL)
    mel = unreal.MaterialEditingLibrary
    frozen = next((unreal.find_object(None, r["object_path"]) for r in graph["nodes"]
                   if r["class"] == "MaterialExpressionScalarParameter" and
                   str(unreal.find_object(None, r["object_path"]).get_editor_property("parameter_name")) == "BakeTime"), None)
    frozen = frozen or expression(mat, unreal.MaterialExpressionScalarParameter, -3400, 900,
                        parameter_name="BakeTime", default_value=0.0,
                        group="01 Baking / Frozen time", desc="Fixed cloud time in seconds; identical in every lighting pass.")
    for row in graph["nodes"]:
        if row["class"] == "MaterialExpressionTime":
            for out in row.get("outputs", []):
                for link in out.get("connected_to", []):
                    assert mel.connect_material_expressions(frozen, "", unreal.find_object(None, link["object_path"]), link["input"])
            mel.delete_material_expression(mat, unreal.find_object(None, row["object_path"]))
        if row["class"] == "MaterialExpressionCollectionParameter":
            node = unreal.find_object(None, row["object_path"])
            # Copy the collection scalar into a local artist parameter, never write the source MPC.
            name = str(node.get_editor_property("parameter_name"))
            collection = node.get_editor_property("collection")
            value = next(p.get_editor_property("default_value") for p in collection.get_editor_property("scalar_parameters")
                         if str(p.get_editor_property("parameter_name")) == name)
            local = expression(mat, unreal.MaterialExpressionScalarParameter, row["x"], row["y"],
                               parameter_name=name, default_value=value, group="03 Shape / Scale")
            for out in row.get("outputs", []):
                for link in out.get("connected_to", []):
                    assert mel.connect_material_expressions(local, "", unreal.find_object(None, link["object_path"]), link["input"])
            mel.delete_material_expression(mat, node)
    mode = expression(mat, unreal.MaterialExpressionScalarParameter, 1800, 900,
                      parameter_name="BakeCoverageMode", default_value=0.0,
                      group="99 Baker internal", desc="Managed by baker. 1 captures view coverage using emissive extinction.")
    density_source = next(r for r in graph["material_properties"] if r["property"] == "MP_SubsurfaceColor" and r["connected"])
    extinction = unreal.find_object(None, density_source["object_path"])
    em = expression(mat, unreal.MaterialExpressionMultiply, 2100, 750)
    mel.connect_material_expressions(extinction, density_source.get("output", ""), em, "A")
    mel.connect_material_expressions(mode, "", em, "B")
    mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    inv = expression(mat, unreal.MaterialExpressionOneMinus, 1800, 1100)
    mel.connect_material_expressions(mode, "", inv, "")
    albedo_source = next(r for r in graph["material_properties"] if r["property"] == "MP_BaseColor" and r["connected"])
    albedo = expression(mat, unreal.MaterialExpressionMultiply, 2100, 1050)
    mel.connect_material_expressions(unreal.find_object(None, albedo_source["object_path"]), albedo_source.get("output", ""), albedo, "A")
    mel.connect_material_expressions(inv, "", albedo, "B")
    mel.connect_material_property(albedo, "", unreal.MaterialProperty.MP_BASE_COLOR)
    zero = expression(mat, unreal.MaterialExpressionConstant, 2100, 1350, r=0.0,
                      desc="No skylight contribution in directional transport bake.")
    mel.connect_material_property(zero, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    groups = {"Cloud Density": "02 Shape / Density", "Mask Bias": "02 Shape / Coverage",
              "Mask Scale": "03 Shape / Scale", "scale": "03 Shape / Scale",
              "Detail": "04 Shape / Detail", "Offset": "05 Shape / Position"}
    for row in graph["nodes"]:
        if row["class"] in ("MaterialExpressionScalarParameter", "MaterialExpressionVectorParameter", "MaterialExpressionTextureSampleParameter2D", "MaterialExpressionTextureSampleParameterVolume"):
            node = unreal.find_object(None, row["object_path"])
            if node:
                name = str(node.get_editor_property("parameter_name"))
                if name in groups:
                    node.set_editor_property("group", groups[name])
    mel.recompile_material(mat)


def configure_far_extinction(graph):
    """Add a view-distance taper after configuring the far-detail filter."""
    mat = unreal.load_asset(MATERIAL)
    mel = unreal.MaterialEditingLibrary
    roots = {r["property"]: r for r in graph["material_properties"] if r["connected"]}
    nodes = [unreal.find_object(None, r["object_path"]) for r in graph["nodes"]]
    mip = next(n for n in nodes if isinstance(n, unreal.MaterialExpressionCustom)
               and "Filter distant" in str(n.get_editor_property("description")))
    fade = next((n for n in nodes if isinstance(n, unreal.MaterialExpressionCustom)
        and "Far low-angle" in str(n.get_editor_property("description"))), None) or expression(mat, unreal.MaterialExpressionCustom, -3100, 3600,
        description="Far low-angle extinction taper; no effect above preserve elevation",
        output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
        code=mip.get_editor_property("code").replace("return max(FarDetailMip,0)*low*far;",
            "return 1-saturate(FarExtinctionFade)*low*far;"))
    strength = next((n for n in nodes if isinstance(n, unreal.MaterialExpressionScalarParameter)
        and str(n.get_editor_property("parameter_name")) == "FarExtinctionFade"), None) or expression(mat, unreal.MaterialExpressionScalarParameter, -4200, 4100,
        parameter_name="FarExtinctionFade", default_value=.98,
        group="06 Far clouds / Detail filtering")
    input_items = []
    for old in mip.get_editor_property("inputs"):
        item = unreal.CustomInput()
        item.set_editor_property("input_name", old.get_editor_property("input_name"))
        input_items.append(item)
    item = unreal.CustomInput()
    item.set_editor_property("input_name", "FarExtinctionFade")
    input_items.append(item)
    fade.set_editor_property("inputs", input_items)
    mip_row = next(r for r in graph["nodes"] if r["object_path"] == mip.get_path_name())
    for pin in mip_row["inputs"]:
        if pin["connected"]:
            assert mel.connect_material_expressions(unreal.find_object(None, pin["connected_object_path"]),
                pin.get("connected_output", ""), fade, pin["name"])
    assert mel.connect_material_expressions(strength, "", fade, "FarExtinctionFade")
    density = roots["MP_SubsurfaceColor"]
    mul = expression(mat, unreal.MaterialExpressionMultiply, 2300, 600)
    assert mel.connect_material_expressions(unreal.find_object(None, density["object_path"]), density.get("output", ""), mul, "A")
    assert mel.connect_material_expressions(fade, "", mul, "B")
    assert mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    # Coverage emission must integrate the same tapered extinction.
    emission = unreal.find_object(None, roots["MP_EmissiveColor"]["object_path"])
    assert mel.connect_material_expressions(mul, "", emission, "A")
    mel.layout_material_expressions(mat)
    mel.recompile_material(mat)


def configure_far_detail(graph):
    """One-time distance/elevation filtering; source assets remain read-only."""
    mel = unreal.MaterialEditingLibrary
    mat = unreal.load_asset(MATERIAL)
    texture_path = ROOT + "/Textures/VT_RXSkyBaking_FilteredNoise"
    if unreal.EditorAssetLibrary.does_asset_exist(texture_path):
        raise RuntimeError("Far-detail setup already exists; inspect before changing it.")
    tex = unreal.EditorAssetLibrary.duplicate_asset(
        "/Game/Custom/Lighting/Clouds/VT_PerlinWorley_Balanced", texture_path)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    save(tex)
    controls = {}
    for i, (name, value) in enumerate((("FarDetailStartKm", 8.0), ("FarDetailEndKm", 28.0),
                                     ("FarDetailMip", 4.0), ("PreserveAboveDegrees", 20.0))):
        controls[name] = expression(mat, unreal.MaterialExpressionScalarParameter, -4200, 3200+i*180,
            parameter_name=name, default_value=value, group="06 Far clouds / Detail filtering")
    pos = expression(mat, unreal.MaterialExpressionWorldPosition, -4200, 2900)
    camera = expression(mat, unreal.MaterialExpressionCameraPositionWS, -4200, 3050)
    custom = expression(mat, unreal.MaterialExpressionCustom, -3600, 3200,
        description="Filter distant low-angle cloud noise; preserve overhead mip zero",
        output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
        code="float3 v=Position-Camera; float d=max(length(v),1); float h=saturate(v.z/d); "
             "float limit=sin(radians(clamp(PreserveAboveDegrees,1,80))); "
             "float low=1-smoothstep(limit*.35,limit,h); "
             "float far=smoothstep(max(FarDetailStartKm,0)*100000,max(FarDetailEndKm,FarDetailStartKm+.01)*100000,d); "
             "return max(FarDetailMip,0)*low*far;")
    sources = {"Position": pos, "Camera": camera, **controls}
    inputs = []
    for name in sources:
        item = unreal.CustomInput()
        item.set_editor_property("input_name", name)
        inputs.append(item)
    custom.set_editor_property("inputs", inputs)
    for name, node in sources.items():
        assert mel.connect_material_expressions(node, "", custom, name)
    rewired = 0
    for row in graph["nodes"]:
        if row["class"] != "MaterialExpressionScalarParameter":
            continue
        node = unreal.find_object(None, row["object_path"])
        if str(node.get_editor_property("parameter_name")) != "Volume Mip":
            continue
        for out in row["outputs"]:
            for link in out["connected_to"]:
                sample = unreal.find_object(None, link["object_path"])
                sample.set_editor_property("texture", tex)
                assert mel.connect_material_expressions(custom, "", sample, link["input"])
                rewired += 1
    assert rewired == 3, rewired
    mel.layout_material_expressions(mat)
    mel.recompile_material(mat)


POLAR_CODE = """
float2 q=(UV-.5)*2; float r=length(q);
if(r>1) return 0;
float theta=r*1.570796326795;
float3 d=float3(-q.y,q.x,0)/max(r,1e-7)*sin(theta); d.z=cos(theta);
float3 c=TextureCubeSampleLevel(Cube,CubeSampler,d,0).rgb;
return float4(max(c,0),1);
"""


def setup_bake_materials():
    cube = unreal.load_asset(ROOT + "/RenderTargets/RT_CloudCube")
    material_custom(ROOT + "/Materials/M_RXSkyBaking_Polar", POLAR_CODE,
                    {"Cube": ("cube", cube), "UV": ("uv", None)})
    default = unreal.load_asset("/Game/RXSkySystem/Textures/T_RXSky_CloudLight_Positive")
    code = """
float2 q=(UV-.5)*2; if(length(q)>1) return 0;
float3 l=float3(.2126,.7152,.0722);
float r=dot(Texture2DSampleLevel(R,Rsampler,UV,0).rgb,l);
float g=dot(Texture2DSampleLevel(G,Gsampler,UV,0).rgb,l);
float b=dot(Texture2DSampleLevel(B,Bsampler,UV,0).rgb,l);
float a=dot(Texture2DSampleLevel(A,Asampler,UV,0).rgb,l);
return float4(max(float3(r,g,b)*4,0),saturate(a));
""".replace("Rsampler", "RSampler").replace("Gsampler", "GSampler").replace("Bsampler", "BSampler").replace("Asampler", "ASampler")
    material_custom(ROOT + "/Materials/M_RXSkyBaking_PackPositive", code,
                    {**{n: ("2d", default) for n in ("R", "G", "B", "A")}, "UV": ("uv", None)})
    negative = code.replace("float a=dot(Texture2DSampleLevel(A,ASampler,UV,0).rgb,l);",
                            "float a=dot((Texture2DSampleLevel(A,ASampler,UV,0).rgb+Texture2DSampleLevel(H1,H1Sampler,UV,0).rgb+Texture2DSampleLevel(H2,H2Sampler,UV,0).rgb+Texture2DSampleLevel(H3,H3Sampler,UV,0).rgb)*.25,l)*4;")
    negative = negative.replace("saturate(a)", "max(a,0)")
    material_custom(ROOT + "/Materials/M_RXSkyBaking_PackNegative", negative,
                    {**{n: ("2d", default) for n in ("R", "G", "B", "A", "H1", "H2", "H3")}, "UV": ("uv", None)})


def setup_face_projector():
    code = """
float2 q=(UV-.5)*2; float r=length(q); if(r>1) return 0;
float theta=r*1.570796326795;
float3 d=float3(-q.y,q.x,0)/max(r,1e-7)*sin(theta); d.z=cos(theta);
float3 ad=abs(d); float2 t; float3 c;
if(ad.z>=ad.x && ad.z>=ad.y){
 if(d.z>=0){t=.5+.5*float2(d.y,d.x)/ad.z; c=Texture2DSampleLevel(F4,F4Sampler,t,0).rgb;}
 else {t=.5+.5*float2(d.y,-d.x)/ad.z; c=Texture2DSampleLevel(F5,F5Sampler,t,0).rgb;}
}else if(ad.x>=ad.y){
 if(d.x>=0){t=.5+.5*float2(d.y,-d.z)/ad.x; c=Texture2DSampleLevel(F0,F0Sampler,t,0).rgb;}
 else {t=.5+.5*float2(-d.y,-d.z)/ad.x; c=Texture2DSampleLevel(F2,F2Sampler,t,0).rgb;}
}else{
 if(d.y>=0){t=.5+.5*float2(-d.x,-d.z)/ad.y; c=Texture2DSampleLevel(F1,F1Sampler,t,0).rgb;}
 else {t=.5+.5*float2(d.x,-d.z)/ad.y; c=Texture2DSampleLevel(F3,F3Sampler,t,0).rgb;}
}
return float4(max(c,0),1);
"""
    code = code.replace(".5+.5*float2", ".5+.4828443874*float2")
    default = unreal.load_asset("/Game/RXSkySystem/Textures/T_RXSky_CloudLight_Positive")
    return material_custom(ROOT + "/Materials/M_RXSkyBaking_Faces", code,
        {**{"F" + str(i): ("2d", default) for i in range(6)}, "UV": ("uv", None)})


PASSES = [("Coverage", 0, 90, 1), ("PX", 0, 20, 0), ("PY", 90, 20, 0),
          ("PZ", 0, 90, 0), ("NX", 180, 20, 0), ("NY", 270, 20, 0),
          ("NZ", 0, -90, 0), ("H0", 0, 0, 0), ("H1", 90, 0, 0),
          ("H2", 180, 0, 0), ("H3", 270, 0, 0)]


def _rt():
    return unreal.RenderingLibrary.create_render_target2d(world(), SIZE, SIZE,
        unreal.TextureRenderTargetFormat.RTF_RGBA16F, unreal.LinearColor(0, 0, 0, 1))


def _draw(rt, mat):
    unreal.RenderingLibrary.clear_render_target2d(world(), rt, unreal.LinearColor(0, 0, 0, 1))
    unreal.RenderingLibrary.draw_material_to_render_target(world(), rt, mat)


def _stats(rt):
    values = []
    for y in range(64, SIZE, 128):
        for x in range(64, SIZE, 128):
            if ((x / SIZE - .5)**2 + (y / SIZE - .5)**2) > .24:
                continue
            c = unreal.RenderingLibrary.read_render_target_raw_pixel(world(), rt, x, y, normalize=False)
            values.append([c.r, c.g, c.b, c.a])
    return {"min": [min(v[i] for v in values) for i in range(4)],
            "max": [max(v[i] for v in values) for i in range(4)],
            "mean": [sum(v[i] for v in values) / len(values) for i in range(4)]}


def bake(name="Cloudsky_1K"):
    """Start a non-blocking editor bake; no external renderer or MCP dependency."""
    global _tick
    require_bake_map()
    static = sys.modules.get("rxsky_static_capture")
    if static and static.active():
        raise RuntimeError("A static cloud bake is already running.")
    native = sys.modules.get("rxsky_native_capture")
    if native and native.active():
        raise RuntimeError("A native cloud bake is already running.")
    source = cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent).get_editor_property("material")
    import rxsky_native_bake
    if rxsky_native_bake.is_supported_source(source):
        import rxsky_static_capture
        return rxsky_static_capture.bake(name)
    if _tick is not None:
        raise RuntimeError("A bake is already running.")
    if not name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for c in name):
        raise ValueError("Bake name must contain only letters, numbers and underscores.")
    folder = ROOT + "/Bakes/" + name
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        raise RuntimeError("Bake already exists; use a new name: " + folder)
    cloud = cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent)
    light_actor = next(a for a in actors() if isinstance(a, unreal.DirectionalLight))
    light = light_actor.get_component_by_class(unreal.DirectionalLightComponent)
    capture = next(a for a in actors() if a.get_actor_label() == "RXSkyBaking_Capture").get_component_by_class(unreal.SceneCaptureComponentCube)
    source = cloud.get_editor_property("material")
    if not source or "BakeCoverageMode" not in {
            str(n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(source)}:
        raise RuntimeError("The active cloud material is an art-review baseline and has no bake coverage output. Review it in the baking level before enabling texture baking.")
    mid = unreal.MaterialLibrary.create_dynamic_material_instance(world(), source)
    for n in ("Phase A", "Phase B"):
        mid.set_scalar_parameter_value(n, 0)
    if native:
        native.STATE.clear()
        native.STATE.update(status="idle")
    if static:
        static.STATE.clear()
        static.STATE.update(status="idle")
    STATE.clear()
    STATE.update(status="running", name=name, folder=folder, phase="configure", index=0,
                 deadline=time.monotonic(), cloud=cloud, source=source, mid=mid,
                 light=light, light_actor=light_actor, rotation=light_actor.get_actor_rotation(),
                 intensity=light.get_editor_property("intensity"), color=light.get_editor_property("light_color"),
                 capture=capture, targets={}, stats={})
    STATE["settings"] = {"resolution": SIZE, "capture_origin": str(capture.get_owner().get_actor_location()),
        "scalars": {str(n): unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(source, n)
                    for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(source)},
        "vectors": {str(n): str(unreal.MaterialEditingLibrary.get_material_instance_vector_parameter_value(source, n))
                    for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(source)},
        "textures": {str(n): str(unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(source, n).get_path_name())
                     for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(source)
                     if unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(source, n)},
        "cloud_layer": {p: cloud.get_editor_property(p) for p in ("layer_bottom_altitude", "layer_height", "tracing_max_distance", "planet_radius")}}
    face_actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        unreal.SceneCapture2D, capture.get_owner().get_actor_location())
    face_actor.set_actor_label("RXSkyBaking_TransientCapture")
    face_capture = face_actor.get_component_by_class(unreal.SceneCaptureComponent2D)
    for prop in ("capture_source", "show_flag_settings"):
        face_capture.set_editor_property(prop, capture.get_editor_property(prop))
    face_capture.set_editor_property("capture_every_frame", False)
    face_capture.set_editor_property("capture_on_movement", False)
    # Review-only sky geometry is visible in the authoring viewport, never in a bake.
    face_capture.set_editor_property("hidden_actors", [a for a in actors() if "RXSkyBakingReviewOnly" in [str(t) for t in a.tags]])
    face_capture.set_editor_property("fov_angle", 92.0)
    face_targets = [_rt() for _ in FACES]
    projector = unreal.MaterialLibrary.create_dynamic_material_instance(world(), unreal.load_asset(ROOT + "/Materials/M_RXSkyBaking_Faces"))
    for i, target in enumerate(face_targets):
        projector.set_texture_parameter_value("F" + str(i), target)
    STATE.update(face_actor=face_actor, face_capture=face_capture, face_targets=face_targets, projector=projector)
    cloud.set_material(mid)
    light.set_intensity(1.0)
    light.set_light_color(unreal.LinearColor(1, 1, 1, 1))
    _tick = unreal.register_slate_post_tick_callback(_advance)
    unreal.log("RXSkyBaking: started " + name)


def _restore():
    global _tick
    if _tick is not None:
        unreal.unregister_slate_post_tick_callback(_tick)
        _tick = None
    try:
        if "cloud" in STATE:
            STATE["cloud"].set_material(STATE["source"])
            STATE["light_actor"].set_actor_rotation(STATE["rotation"], False)
            STATE["light"].set_intensity(STATE["intensity"])
            STATE["light"].set_editor_property("light_color", STATE["color"])
    finally:
        if STATE.get("face_actor"):
            unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(STATE["face_actor"])
        # Never retain a UWorld/actor/MID through the module across map transitions.
        for key in ("cloud", "source", "mid", "light", "light_actor", "rotation", "color", "capture", "targets", "face_actor", "face_capture", "face_targets", "projector"):
            STATE.pop(key, None)


def cancel():
    static = sys.modules.get("rxsky_static_capture")
    if static and static.active():
        return static.cancel()
    native = sys.modules.get("rxsky_native_capture")
    if native and native.active():
        return native.cancel()
    _restore()
    STATE["status"] = "cancelled"


def _advance(delta):
    global _advancing
    if _advancing or STATE.get("status") != "running":
        return
    if time.monotonic() < STATE["deadline"]:
        return
    _advancing = True
    try:
        require_bake_map()
        phase = STATE["phase"]
        if phase == "configure":
            name, az, el, coverage = PASSES[STATE["index"]]
            STATE["mid"].set_scalar_parameter_value("BakeCoverageMode", coverage)
            # DirectionalLight forward is photon travel, opposite the direction toward the source.
            STATE["light_actor"].set_actor_rotation(unreal.Rotator(pitch=-el, yaw=az + 180, roll=0), False)
            STATE["phase"] = "capture"
            STATE["face_index"] = 0
            STATE["deadline"] = time.monotonic() + 1.5
        elif phase == "capture":
            i = STATE["face_index"]
            pitch, yaw = FACES[i]
            STATE["face_actor"].set_actor_rotation(unreal.Rotator(pitch=pitch, yaw=yaw, roll=0), False)
            STATE["face_capture"].set_editor_property("texture_target", STATE["face_targets"][i])
            STATE["face_capture"].capture_scene()
            STATE["face_index"] += 1
            STATE["phase"] = "project" if STATE["face_index"] == len(FACES) else "capture"
            STATE["deadline"] = time.monotonic() + .4
        elif phase == "project":
            name = PASSES[STATE["index"]][0]
            rt = _rt()
            _draw(rt, STATE["projector"])
            STATE["targets"][name] = rt
            stats = _stats(rt)
            STATE["stats"][name] = stats
            if not all(math.isfinite(v) for row in stats.values() for v in row):
                raise RuntimeError("Non-finite capture: " + name)
            if name == "Coverage" and (stats["max"][0] <= .001 or stats["max"][0] > 1.03):
                raise RuntimeError("Coverage capture outside expected range: " + str(stats))
            unreal.log("RXSkyBaking: " + name + " " + str(stats["mean"]))
            STATE["index"] += 1
            STATE["phase"] = "configure" if STATE["index"] < len(PASSES) else "pack"
        elif phase == "pack":
            _pack()
            _restore()
            STATE["status"] = "complete"
            unreal.log("RXSkyBaking COMPLETE: " + STATE["folder"])
    except Exception as exc:
        _restore()
        STATE["status"] = "failed"
        STATE["error"] = str(exc)
        unreal.log_error("RXSkyBaking failed: " + str(exc))
    finally:
        _advancing = False


def _pack():
    targets = STATE["targets"]
    outputs = {}
    for suffix, names in (("Positive", {"R": "PX", "G": "PY", "B": "PZ", "A": "Coverage"}),
                          ("Negative", {"R": "NX", "G": "NY", "B": "NZ", "A": "H0", "H1": "H1", "H2": "H2", "H3": "H3"})):
        mat = unreal.MaterialLibrary.create_dynamic_material_instance(world(), unreal.load_asset(ROOT + "/Materials/M_RXSkyBaking_Pack" + suffix))
        for parameter, target in names.items():
            mat.set_texture_parameter_value(parameter, targets[target])
        rt = _rt()
        _draw(rt, mat)
        STATE["stats"][suffix] = _stats(rt)
        path = STATE["folder"] + "/T_" + STATE["name"] + "_" + suffix
        tex = unreal.RenderingLibrary.render_target_create_static_texture2d_editor_only(rt, path,
            unreal.TextureCompressionSettings.TC_HDR, unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        if not tex:
            raise RuntimeError("Texture creation failed: " + path)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        unreal.EditorAssetLibrary.set_metadata_tag(tex, "RXSkyBaking.Settings", json.dumps(STATE["settings"]))
        save(tex)
        outputs[suffix] = tex.get_path_name()
    STATE["outputs"] = outputs
    report = {"name": STATE["name"], "settings": STATE["settings"], "stats": STATE["stats"],
              "outputs": outputs, "transport_gain": 4, "phase_g": 0, "scatter_octaves": "material-defined",
              "projection": "RX hemisphere azimuthal equidistant; uv=.5+acos(z)/pi*(y,-x)/length(xy)",
              "negative_alpha": "mean of four horizon directional captures * transport_gain"}
    folder = Path(unreal.Paths.project_saved_dir()) / "RXSkyBaking" / STATE["name"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bake.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (folder.parent / "latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


def status():
    static = sys.modules.get("rxsky_static_capture")
    native = sys.modules.get("rxsky_native_capture")
    if native and native.active():
        return native.status()
    if static and static.STATE.get("status") != "idle":
        return static.status()
    native = sys.modules.get("rxsky_native_capture")
    if native and native.STATE.get("status") != "idle":
        return native.status()
    return {k: STATE[k] for k in ("status", "name", "index", "phase", "folder", "error", "outputs", "stats") if k in STATE}


def _bake_report_path(name=None):
    """Named published bakes use migrated reports; fresh captures remain local."""
    saved = Path(unreal.Paths.project_saved_dir()) / "RXSkyBaking"
    published = Path(unreal.Paths.project_content_dir()) / "RXSkySystem" / "Baking" / "Bakes"
    roots = (published, saved) if name else (saved, published)
    if name and any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for c in name):
        raise ValueError("Use letters, numbers and underscores in the bake name")
    relative = (Path(name) / "bake.json",) if name else (Path("latest_static.json"), Path("latest.json"))
    for root in roots:
        for item in relative:
            path = root / item
            if path.is_file():
                if not name and root == saved:
                    # A local latest pointer may predate the content move.
                    local_name = json.loads(path.read_text(encoding="utf-8")).get("name", "")
                    if local_name and all(c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for c in local_name):
                        migrated = published / local_name / "bake.json"
                        if migrated.is_file():
                            return migrated
                return path
    raise FileNotFoundError("No saved or committed bake report; create a bake first")


def apply_bake(name=None):
    """Assign an existing bake to the dedicated RX preview instances only."""
    native = sys.modules.get("rxsky_native_capture")
    static = sys.modules.get("rxsky_static_capture")
    if _tick is not None or (native and native.active()) or (static and static.active()):
        raise RuntimeError("Wait for the current bake to finish.")
    path = _bake_report_path(name)
    report = json.loads(path.read_text(encoding="utf-8"))
    outputs = report["outputs"]
    for output in outputs.values():
        if not output.startswith(ROOT + "/Bakes/"):
            raise ValueError("Unexpected output path: " + output)
    if "Packed" in outputs:
        if report.get("status") != "complete" or not report.get("restoration", {}).get("ok"):
            raise RuntimeError("Only a completed, restored static bake can be applied")
        import rxsky_static_material as material
        if not unreal.EditorAssetLibrary.does_asset_exist(material.TARGET):
            material.create()
        material.apply(outputs["Packed"], report["normalization_scale"])
        for path in (material.TARGET, material.SHADOW,
                ROOT + "/Materials/MI_RXSkyBaking_PreviewClouds",
                ROOT + "/Materials/MI_RXSkyBaking_PreviewShadow"):
            if not save(unreal.load_asset(path)):
                raise RuntimeError("Could not save static preview asset: " + path)
        return outputs
    for suffix, parameters in (("Clouds", ("Positive", "Negative")), ("Shadow", ("Positive",))):
        mi = unreal.load_asset(ROOT + "/Materials/MI_RXSkyBaking_Preview" + suffix)
        # Explicitly selecting an archived two-texture bake restores its parent.
        if "Static" in mi.get_editor_property("parent").get_name():
            parent = (ROOT + "/Materials/M_RXSkyBaking_CloudsNativeEnvironment"
                if report.get("transport_gain") == 4 else "/Game/RXSkySystem/Materials/M_RXSky_Clouds")
            if suffix == "Shadow":
                parent = "/Game/RXSkySystem/Materials/M_RXSky_CloudShadow"
            unreal.MaterialEditingLibrary.set_material_instance_parent(mi, unreal.load_asset(parent))
            mi.set_editor_property("texture_parameter_values", [])
        for parameter in parameters:
            unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi, parameter, unreal.load_asset(outputs[parameter]))
        if suffix == "Clouds":
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "BakeAnisotropy", 0)
        unreal.MaterialEditingLibrary.update_material_instance(mi)
        save(mi)
    if world().get_path_name().split(".")[0] == PREVIEW_MAP:
        for actor in actors():
            if actor.get_class().get_path_name().startswith(ROOT + "/Blueprints/BP_RXSkyBaking_Preview"):
                # Update the active MID as well as its source, then preserve existing time controls.
                for component in actor.get_components_by_class(unreal.StaticMeshComponent):
                    for index in range(component.get_num_materials()):
                        mi = component.get_material(index)
                        if isinstance(mi, unreal.MaterialInstanceDynamic):
                            for parameter in unreal.MaterialEditingLibrary.get_texture_parameter_names(mi):
                                if str(parameter) in outputs:
                                    mi.set_texture_parameter_value(parameter, unreal.load_asset(outputs[str(parameter)]))
                            mi.set_scalar_parameter_value("BakeAnisotropy", 0)
                actor.call_method("UpdateSky")
    unreal.log("RXSkyBaking: assigned preview " + report["name"])
    return outputs


def open_settings():
    material = unreal.load_asset(INSTANCE)
    if world().get_path_name().split(".")[0] == BAKE_MAP:
        material = cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent).get_editor_property("material")
    unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([material])


def select_capture():
    require_bake_map()
    unreal.get_editor_subsystem(unreal.EditorActorSubsystem).set_selected_level_actors(
        [a for a in actors() if a.get_actor_label() == "RXSkyBaking_Capture"])


def show_status():
    unreal.EditorDialog.show_message("RXSkyBaking", json.dumps(status(), ensure_ascii=False, indent=2), unreal.AppMsgType.OK)


def register_menu():
    menus = unreal.ToolMenus.get()
    parent = menus.extend_menu("LevelEditor.MainMenu")
    menu = parent.add_sub_menu("RXSkyBaking", "RXSkyBaking", "RXSkyBaking", "RXSkyBaking")
    actions = [
        ("Settings", "구름 파라미터 조절", "open_settings()"),
        ("Capture", "베이킹 위치 선택", "select_capture()"),
        ("Bake1K", "1K 스태틱 구름 베이킹", "bake('Static_1K_'+time.strftime('%Y%m%d_%H%M%S'))"),
        ("Apply", "최근 결과를 RX 프리뷰에 적용", "apply_bake()"),
        ("Status", "베이킹 상태", "show_status()"),
        ("Cancel", "베이킹 취소", "cancel()"),
    ]
    for key, label, command in actions:
        entry = unreal.ToolMenuEntry(name="RXSkyBaking." + key, type=unreal.MultiBlockType.MENU_ENTRY)
        entry.set_label(label)
        entry.set_string_command(unreal.ToolMenuStringCommandType.PYTHON, "", "import time, rxsky_baking; rxsky_baking." + command)
        menu.add_menu_entry("Baking", entry)
    menus.refresh_all_widgets()
