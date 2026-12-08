"""Author a fresh three-direction, one-texture static cloud bake.

Editor-only: import has no side effects. bake() requires the baking map,
temporarily changes native capture settings, and restores them on every exit.
The original material and existing HDR bakes are read-only. Runtime outputs
contain only texture pixels and metadata, never an editor/plugin dependency.
"""
import json
import math
import re
import time
from pathlib import Path

import unreal
import rxsky_baking as base
import rxsky_bake_quality as quality
import rxsky_native_bake as materials
import rxsky_native_capture as native


ENCODING_POWER = .75
COVERAGE_EPSILON = .005
NORMALIZATION_COVERAGE = .05
ELEVATION_DEGREES = math.degrees(math.atan(.5))
PASSES = (("Coverage", 0.0, 90.0, True),
          ("D0", 0.0, ELEVATION_DEGREES, False),
          ("D1", 120.0, ELEVATION_DEGREES, False),
          ("D2", 240.0, ELEVATION_DEGREES, False))
STATE = {"status": "idle"}
_tick = None
_advancing = False
_OBJECT_KEYS = ("cloud", "source", "prepared", "light", "light_actor", "rotation",
                "color", "face_actor", "face_capture", "faces", "raw", "projector",
                "accumulator", "targets", "work_targets", "work_materials")


def active():
    return _tick is not None or STATE.get("status") == "running"


def status():
    return {key: STATE[key] for key in ("status", "name", "folder", "phase", "index",
        "face_index", "sample", "captures", "error", "outputs", "stats", "restoration",
        "normalization_scale", "packing") if key in STATE}


def encode_conditional(transport, coverage, scale):
    """Pure reference math, before dilation and lossy delivery compression."""
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Normalization scale must be finite and positive")
    values = tuple(float(v) for v in transport)
    if len(values) != 3 or not all(math.isfinite(v) for v in values) or not math.isfinite(coverage):
        raise ValueError("Expected finite RGB transport and coverage")
    alpha = min(max(coverage, 0.0), 1.0)
    encoded = tuple(min(max(v / max(alpha, COVERAGE_EPSILON) / scale, 0.0), 1.0)
                    ** ENCODING_POWER for v in values)
    return encoded + (alpha,)


def decode_transport(packed, scale):
    """Reference premultiplied transport: multiply coverage exactly once."""
    return tuple(max(float(v), 0.0) ** (1.0 / ENCODING_POWER) * scale * packed[3]
                 for v in packed[:3])


def _rt(size, rgba8=False):
    fmt = (unreal.TextureRenderTargetFormat.RTF_RGBA8 if rgba8
           else unreal.TextureRenderTargetFormat.RTF_RGBA16F)
    # RTF_RGBA8 (not RTF_RGBA8_SRGB) is linear, including its alpha channel.
    result = unreal.RenderingLibrary.create_render_target2d(base.world(), size, size, fmt,
        unreal.LinearColor(0, 0, 0, 1))
    if not result:
        raise RuntimeError("Could not allocate static cloud render target")
    return result


def _material(name, code, textures):
    path = STATE["folder"] + "/Materials/M_Static_" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError("Refusing to overwrite a packing material: " + path)
    default = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    if not default:
        raise RuntimeError("Engine white texture is unavailable")
    parent = base.material_custom(path, code,
        {**{name: ("2d", default) for name in textures}, "UV": ("uv", None)})
    if not parent or not base.save(parent):
        raise RuntimeError("Could not save new packing material: " + path)
    mid = unreal.MaterialLibrary.create_dynamic_material_instance(
        None, parent, creation_flags=unreal.MIDCreationFlags.TRANSIENT)
    if not mid:
        raise RuntimeError("Could not create packing MID")
    for key, texture in textures.items():
        mid.set_texture_parameter_value(key, texture)
    STATE["work_materials"].append(mid)
    return mid


def _draw(rt, material):
    base._draw(rt, material)
    # Flush before a subsequent pass reads/reuses the source render target.
    unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), rt, 0, 0, normalize=False)


def _stats(rt):
    """Sample across the actual output size, including the full 2K hemisphere."""
    size = int(rt.get_editor_property("size_x"))
    stride = max(1, size // 8)
    values = []
    for y in range(stride // 2, size, stride):
        for x in range(stride // 2, size, stride):
            if ((x / size - .5)**2 + (y / size - .5)**2) > .24:
                continue
            c = unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), rt, x, y, normalize=False)
            values.append([c.r, c.g, c.b, c.a])
    return {"min": [min(v[i] for v in values) for i in range(4)],
            "max": [max(v[i] for v in values) for i in range(4)],
            "mean": [sum(v[i] for v in values)/len(values) for i in range(4)]}


def _projector(faces):
    code = """
float2 q=(UV-.5)*2; float r=length(q); if(r>1) return 0;
float theta=r*1.570796326795;
float3 d=float3(-q.y,q.x,0)/max(r,1e-7)*sin(theta); d.z=cos(theta);
float3 ad=abs(d); float2 t; float3 c;
if(ad.z>=ad.x && ad.z>=ad.y){
 if(d.z>=0){t=.5+.4828443874*float2(d.y,d.x)/ad.z; c=Texture2DSampleLevel(F4,F4Sampler,t,0).rgb;}
 else {t=.5+.4828443874*float2(d.y,-d.x)/ad.z; c=Texture2DSampleLevel(F5,F5Sampler,t,0).rgb;}
}else if(ad.x>=ad.y){
 if(d.x>=0){t=.5+.4828443874*float2(d.y,-d.z)/ad.x; c=Texture2DSampleLevel(F0,F0Sampler,t,0).rgb;}
 else {t=.5+.4828443874*float2(-d.y,-d.z)/ad.x; c=Texture2DSampleLevel(F2,F2Sampler,t,0).rgb;}
}else{
 if(d.y>=0){t=.5+.4828443874*float2(-d.x,-d.z)/ad.y; c=Texture2DSampleLevel(F1,F1Sampler,t,0).rgb;}
 else {t=.5+.4828443874*float2(d.x,-d.z)/ad.y; c=Texture2DSampleLevel(F3,F3Sampler,t,0).rgb;}
}
return float4(max(c,0),1);
"""
    return _material("Faces", code, {"F" + str(i): value for i, value in enumerate(faces)})


def _check_accumulation(accumulator):
    src, dst = _rt(16), _rt(16)
    unreal.RenderingLibrary.clear_render_target2d(base.world(), src, unreal.LinearColor(1, .5, .25, 1))
    unreal.RenderingLibrary.clear_render_target2d(base.world(), dst, unreal.LinearColor(0, 0, 0, 1))
    accumulator.set_texture_parameter_value("Source", src)
    for _ in range(quality.FACE_SAMPLES):
        unreal.RenderingLibrary.draw_material_to_render_target(base.world(), dst, accumulator)
    pixel = unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), dst, 8, 8, normalize=False)
    values = [pixel.r, pixel.g, pixel.b]
    if any(abs(a-b) > .002 for a, b in zip(values, (1, .5, .25))):
        raise RuntimeError("Linear capture averaging failed: " + str(values))
    return values


def bake(name, keep_hdr=True, dilation_pixels=4, output_resolution=1024):
    """Start four genuine HQ captures; poll status(), or cancel() to restore.

    Output Packed is linear BC7 RGBA. Optional HDR is unnormalised integrated
    transport RGB + original coverage A, so it can be repacked losslessly later.
    Normalization uses only coverage >= .05, avoiding thin-pixel noise. RGB
    dilation extends reliable conditional lighting; it never expands alpha.
    """
    global _tick
    base.require_bake_map()
    if active() or native.active() or base._tick is not None:
        raise RuntimeError("A cloud bake is already running")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("Use letters, numbers and underscores in the bake name")
    if isinstance(dilation_pixels, bool) or not isinstance(dilation_pixels, int) or not 0 <= dilation_pixels <= 16:
        raise ValueError("dilation_pixels must be an integer from 0 to 16")
    if type(output_resolution) is not int or output_resolution not in (1024, 2048):
        raise ValueError("output_resolution must be 1024 or 2048")
    folder = base.ROOT + "/Bakes/" + name
    report_folder = Path(unreal.Paths.project_saved_dir()) / "RXSkyBaking" / name
    if unreal.EditorAssetLibrary.does_directory_exist(folder) or report_folder.exists():
        raise RuntimeError("Use a fresh bake name: " + folder)
    cloud = base.cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent)
    source = cloud.get_editor_property("material")
    lights = [a for a in base.actors() if isinstance(a, unreal.DirectionalLight)]
    cameras = [a for a in base.actors() if a.get_actor_label() == "RXSkyBaking_ReviewCamera"]
    if len(lights) != 1 or len(cameras) != 1:
        raise RuntimeError("Exactly one directional light and one baking review camera are required")
    origin = cameras[0].get_actor_location()
    light_actor = lights[0]
    light = light_actor.get_component_by_class(unreal.DirectionalLightComponent)
    before = quality.snapshot(cloud)
    atmosphere = quality._read_cvar("r.SkyAtmosphere", "int")
    STATE.clear()
    STATE.update(status="running", name=name, folder=folder, phase="prepare", index=0,
        face_index=0, sample=0, captures=0, cloud=cloud, source=source,
        light=light, light_actor=light_actor, rotation=light_actor.get_actor_rotation(),
        intensity=light.get_editor_property("intensity"), color=light.get_editor_property("light_color"),
        quality_before=before, atmosphere_before=atmosphere, targets={}, stats={},
        work_targets=[], work_materials=[], keep_hdr=bool(keep_hdr),
        dilation_pixels=dilation_pixels, output_resolution=output_resolution, started=time.monotonic())
    try:
        prepared = materials.prepare(source, folder)
        STATE["prepared"] = prepared
        applied = quality.apply(cloud, profile=prepared.get("quality_profile", "native"))
        STATE["quality"] = applied
        quality._write_cvar("r.SkyAtmosphere", "int", 0)
        if quality._read_cvar("r.SkyAtmosphere", "int") != 0:
            raise RuntimeError("Sky background suppression failed")
        actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            unreal.SceneCapture2D, origin, transient=True)
        if not actor:
            raise RuntimeError("Could not create the transient capture actor")
        STATE["face_actor"] = actor
        actor.set_actor_label("RXSkyBaking_TransientStaticCapture")
        capture = actor.get_component_by_class(unreal.SceneCaptureComponent2D)
        STATE["face_capture"] = capture
        for prop, value in (("capture_every_frame", False), ("capture_on_movement", False),
            ("always_persist_rendering_state", True), ("fov_angle", 92.0),
            ("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)):
            capture.set_editor_property(prop, value)
        disabled = ("Fog", "VolumetricFog", "SkyLighting", "Bloom", "EyeAdaptation", "ToneCurve", "ColorGrading")
        flags = [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False) for n in disabled]
        flags += [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=True) for n in ("Atmosphere", "Cloud")]
        capture.set_editor_property("show_flag_settings", flags)
        for hidden in base.actors():
            if isinstance(hidden, unreal.StaticMeshActor):
                capture.hide_actor_components(hidden)
        STATE["raw"] = _rt(quality.FACE_RESOLUTION)
        STATE["faces"] = [_rt(quality.FACE_RESOLUTION) for _ in base.FACES]
        capture.set_editor_property("texture_target", STATE["raw"])
        STATE["projector"] = _projector(STATE["faces"])
        accumulator = _material("Accumulate", "return float4(Texture2DSampleLevel(Source,SourceSampler,UV,0).rgb/"
            + str(float(quality.FACE_SAMPLES)) + ",0);", {"Source": STATE["raw"]})
        parent = accumulator.get_editor_property("parent")
        parent.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        unreal.MaterialEditingLibrary.recompile_material(parent)
        if not base.save(parent):
            raise RuntimeError("Could not save additive capture material")
        STATE["accumulator"] = accumulator
        STATE["accumulation_check"] = _check_accumulation(accumulator)
        accumulator.set_texture_parameter_value("Source", STATE["raw"])
        STATE["settings"] = {
            "schema": "RXSkyBaking.StaticThreeBasis.v1", "resolution": output_resolution,
            "face_resolution": quality.FACE_RESOLUTION, "samples_per_face": quality.FACE_SAMPLES,
            "averaging": "linear RGB mean of eight actual captures", "passes": list(PASSES),
            "capture_origin": [origin.x, origin.y, origin.z], "capture_origin_source": cameras[0].get_path_name(),
            "source_material": source.get_path_name(), "source_parameters": prepared["source_parameters"],
            "bake_materials": prepared["paths"], "quality": applied["readback"],
            "cloud_layer": {p: cloud.get_editor_property(p) for p in
                ("layer_bottom_altitude", "layer_height", "tracing_max_distance", "planet_radius")},
            "transport_octaves": prepared["transport_octaves"], "phase_g": 0, "coverage_octaves": 0,
            "sun_lux": 1, "sky_atmosphere": 0, "persistent_capture_state": True,
            "capture_source": "SCS_SCENE_COLOR_HDR", "keep_hdr": bool(keep_hdr)}
        light.set_intensity(1)
        light.set_light_color(unreal.LinearColor(1, 1, 1, 1))
        STATE.update(phase="configure", deadline=time.monotonic()+2)
        _tick = unreal.register_slate_post_tick_callback(_advance)
        return status()
    except Exception as exc:
        STATE.update(status="failed", error=str(exc))
        _restore()
        _report(False)
        raise


def _restore():
    global _tick
    # A report I/O failure may reach cleanup twice. Never erase an earlier
    # restoration failure after the live references have already been released.
    errors = list(STATE.get("restoration", {}).get("errors", []))
    def attempt(label, fn):
        try:
            fn()
        except Exception as exc:
            errors.append(label + ": " + str(exc))
    if _tick is not None:
        handle, _tick = _tick, None
        attempt("unregister", lambda: unreal.unregister_slate_post_tick_callback(handle))
    if "cloud" in STATE:
        attempt("material", lambda: STATE["cloud"].set_material(STATE["source"]))
        attempt("light rotation", lambda: STATE["light_actor"].set_actor_rotation(STATE["rotation"], False))
        attempt("light intensity", lambda: STATE["light"].set_intensity(STATE["intensity"]))
        attempt("light color", lambda: STATE["light"].set_editor_property("light_color", STATE["color"]))
        def restore_quality():
            result = quality.restore(STATE["cloud"], STATE["quality_before"])
            STATE["quality_restoration"] = result
            errors.extend(result["errors"])
        attempt("quality", restore_quality)
        attempt("atmosphere", lambda: quality._write_cvar("r.SkyAtmosphere", "int", STATE["atmosphere_before"]))
        def check_atmosphere():
            if quality._read_cvar("r.SkyAtmosphere", "int") != STATE["atmosphere_before"]:
                raise RuntimeError("Sky atmosphere restoration readback failed")
        attempt("atmosphere readback", check_atmosphere)
    if STATE.get("face_actor"):
        def destroy_capture():
            if not unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(STATE["face_actor"]):
                raise RuntimeError("Could not destroy temporary capture actor")
        attempt("capture actor", destroy_capture)
    for key in _OBJECT_KEYS:
        STATE.pop(key, None)
    STATE["restoration"] = {"ok": not errors, "errors": errors}


def cancel():
    if active():
        STATE["status"] = "cancelled"
        _restore()
        _report(False)
    return status()


def _advance(delta):
    global _advancing
    if _advancing or STATE.get("status") != "running" or time.monotonic() < STATE["deadline"]:
        return
    _advancing = True
    try:
        base.require_bake_map()
        phase = STATE["phase"]
        if phase == "configure":
            name, az, el, coverage = PASSES[STATE["index"]]
            STATE["cloud"].set_material(STATE["prepared"]["coverage" if coverage else "transport"])
            STATE["light_actor"].set_actor_rotation(unreal.Rotator(pitch=-el, yaw=az+180, roll=0), False)
            STATE.update(phase="face", face_index=0, deadline=time.monotonic()+.5)
        elif phase == "face":
            i = STATE["face_index"]
            pitch, yaw = base.FACES[i]
            STATE["face_actor"].set_actor_rotation(unreal.Rotator(pitch=pitch, yaw=yaw, roll=0), False)
            unreal.RenderingLibrary.clear_render_target2d(base.world(), STATE["faces"][i], unreal.LinearColor(0, 0, 0, 1))
            STATE.update(phase="capture", sample=0)
        elif phase == "capture":
            STATE["face_capture"].capture_scene()
            STATE.update(phase="accumulate", deadline=time.monotonic()+.05)
        elif phase == "accumulate":
            target = STATE["faces"][STATE["face_index"]]
            unreal.RenderingLibrary.draw_material_to_render_target(base.world(), target, STATE["accumulator"])
            unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), target, 0, 0, normalize=False)
            STATE["sample"] += 1
            STATE["captures"] += 1
            if STATE["sample"] < quality.FACE_SAMPLES:
                STATE["phase"] = "capture"
            else:
                STATE["face_index"] += 1
                STATE["phase"] = "face" if STATE["face_index"] < len(base.FACES) else "project"
        elif phase == "project":
            name = PASSES[STATE["index"]][0]
            rt = _rt(STATE["output_resolution"])
            _draw(rt, STATE["projector"])
            stats = _stats(rt)
            if not all(math.isfinite(v) for row in stats.values() for v in row):
                raise RuntimeError("Non-finite capture: " + name)
            if name == "Coverage" and (stats["max"][0] <= .05 or stats["max"][0] > 1.03 or stats["min"][0] > .05):
                raise RuntimeError("Coverage must include clear sky and cloud bodies: " + str(stats))
            STATE["targets"][name], STATE["stats"][name] = rt, stats
            STATE["index"] += 1
            STATE["phase"] = "configure" if STATE["index"] < len(PASSES) else "pack"
        elif phase == "pack":
            _pack()
            _restore()
            STATE["status"] = "complete" if STATE["restoration"]["ok"] else "failed"
            _report(STATE["status"] == "complete")
    except Exception as exc:
        STATE.update(status="failed", error=str(exc))
        _restore()
        _report(False)
        unreal.log_error("RXSkyBaking static capture failed: " + str(exc))
    finally:
        _advancing = False


def _maximum(texture, name):
    """Full-image GPU max, not sparse sampling: every input texel contributes."""
    code = """
uint w,h; Source.GetDimensions(w,h); float2 o=.5/float2(w,h);
float4 a=Texture2DSampleLevel(Source,SourceSampler,UV+float2(-o.x,-o.y),0);
float4 b=Texture2DSampleLevel(Source,SourceSampler,UV+float2(o.x,-o.y),0);
float4 c=Texture2DSampleLevel(Source,SourceSampler,UV+float2(-o.x,o.y),0);
float4 d=Texture2DSampleLevel(Source,SourceSampler,UV+o,0);
return max(max(a,b),max(c,d));
"""
    mat = _material("Max_" + name, code, {"Source": texture})
    size = STATE["output_resolution"]
    while size > 1:
        size //= 2
        dst = _rt(size)
        _draw(dst, mat)
        STATE["work_targets"].append(dst)
        mat.set_texture_parameter_value("Source", dst)
        texture = dst
    c = unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), texture, 0, 0, normalize=False)
    result = [float(c.r), float(c.g), float(c.b), float(c.a)]
    if not all(math.isfinite(v) for v in result):
        raise RuntimeError("Non-finite full-image maximum: " + name)
    return result


def _save_texture(rt, suffix, compression):
    path = STATE["folder"] + "/T_" + STATE["name"] + "_" + suffix
    tex = unreal.RenderingLibrary.render_target_create_static_texture2d_editor_only(rt, path,
        compression, unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    if not tex or tex.get_path_name().split(".", 1)[0] != path:
        raise RuntimeError("Could not create exact new output: " + path)
    for prop, value in (("srgb", False), ("compression_no_alpha", False),
                        ("filter", unreal.TextureFilter.TF_TRILINEAR),
                        ("address_x", unreal.TextureAddress.TA_CLAMP),
                        ("address_y", unreal.TextureAddress.TA_CLAMP)):
        tex.set_editor_property(prop, value)
    if (tex.get_editor_property("srgb") or tex.get_editor_property("compression_no_alpha")
            or tex.get_editor_property("compression_settings") != compression):
        raise RuntimeError("Linear RGBA delivery contract failed")
    if compression == unreal.TextureCompressionSettings.TC_BC7:
        tex.set_editor_property("never_stream", True)
        tex.set_editor_property("lossy_compression_amount", unreal.TextureLossyCompressionAmount.TLCA_NONE)
        tex.set_editor_property("compress_final", True)
    unreal.EditorAssetLibrary.set_metadata_tag(tex, "RXSkyBaking.StaticSettings",
        json.dumps({**STATE["settings"], "packing": STATE["packing"], "role": suffix}))
    if not base.save(tex):
        raise RuntimeError("Could not save new texture: " + path)
    return tex.get_path_name()


def _pack():
    size = STATE["output_resolution"]
    targets = STATE["targets"]
    master = _rt(size)
    pack = _material("Master", """
float3 l=float3(.2126,.7152,.0722);
float3 t=float3(dot(Texture2DSampleLevel(D0,D0Sampler,UV,0).rgb,l),
 dot(Texture2DSampleLevel(D1,D1Sampler,UV,0).rgb,l),
 dot(Texture2DSampleLevel(D2,D2Sampler,UV,0).rgb,l));
float a=saturate(dot(Texture2DSampleLevel(Coverage,CoverageSampler,UV,0).rgb,l));
return float4(max(t,0),a);
""", targets)
    _draw(master, pack)
    STATE["work_targets"].append(master)
    conditional = _rt(size)
    seed = _material("Conditional", """
float4 p=Texture2DSampleLevel(Source,SourceSampler,UV,0);
float valid=p.a>=0.005 ? 1 : 0;
return float4(max(p.rgb,0)/max(p.a,0.005)*valid,valid);
""", {"Source": master})
    _draw(conditional, seed)
    STATE["work_targets"].append(conditional)
    reliable = _rt(size)
    reference = _material("ReferenceRange", """
float4 p=Texture2DSampleLevel(Source,SourceSampler,UV,0);
return float4(p.a>=0.05 ? max(p.rgb,0)/max(p.a,0.005) : float3(0,0,0),1);
""", {"Source": master})
    _draw(reliable, reference)
    STATE["work_targets"].append(reliable)
    reliable_max = _maximum(reliable, "Reliable")[:3]
    all_max = _maximum(conditional, "Conditional")[:3]
    scale = max(reliable_max) * 1.02
    if not math.isfinite(scale) or scale <= 1e-8:
        raise RuntimeError("No reliable positive cloud transport for normalization")
    STATE["normalization_scale"] = scale
    if STATE["dilation_pixels"]:
        dilate = _material("Dilate", """
uint w,h; Source.GetDimensions(w,h); float2 texel=1.0/float2(w,h);
float4 center=Texture2DSampleLevel(Source,SourceSampler,UV,0);
if(center.a>0) return center;
float4 best=0;
[unroll] for(int y=-1;y<=1;y++) [unroll] for(int x=-1;x<=1;x++) {
 float4 p=Texture2DSampleLevel(Source,SourceSampler,UV+float2(x,y)*texel,0);
 if(p.a>best.a) best=p;
}
// A here is temporary support confidence, not output cloud coverage.
return float4(best.rgb,best.a*.5);
""", {"Source": conditional})
        for _ in range(STATE["dilation_pixels"]):
            dst = _rt(size)
            _draw(dst, dilate)
            STATE["work_targets"].append(dst)
            dilate.set_texture_parameter_value("Source", dst)
            conditional = dst
    encoded = _rt(size, rgba8=True)
    encode = _material("Encode", """
float3 c=Texture2DSampleLevel(Conditional,ConditionalSampler,UV,0).rgb;
float a=saturate(Texture2DSampleLevel(Master,MasterSampler,UV,0).a);
return float4(pow(saturate(c / SCALE),0.75),a);
""".replace("SCALE", format(scale, ".17g")), {"Conditional": conditional, "Master": master})
    _draw(encoded, encode)
    STATE["work_targets"].append(encoded)
    STATE["packing"] = {
        "channels": {"R": "azimuth 0", "G": "azimuth 120", "B": "azimuth 240", "A": "coverage"},
        "elevation_degrees": ELEVATION_DEGREES, "encoding_power": ENCODING_POWER,
        "coverage_epsilon": COVERAGE_EPSILON, "normalization_coverage_min": NORMALIZATION_COVERAGE,
        "normalization_scale": scale, "normalization_headroom": 1.02,
        "conditional_max_reliable": reliable_max, "conditional_max_all_seed_pixels": all_max,
        "high_coverage_clipping": any(v > scale for v in reliable_max),
        "thin_pixel_clipping_possible": any(v > scale for v in all_max),
        "dilation_pixels": STATE["dilation_pixels"],
        "rgb": "pow(clamp((transport/coverage)/normalization_scale,0,1),0.75), RGB-only edge dilation",
        "alpha": "original coverage; no dilation or power; RGBA8/BC7 quantization only",
        "decode": "pow(rgb,1/0.75)*normalization_scale; multiply coverage exactly once",
        "format": "linear RGBA8 source, BC7 output, nonconstant alpha preserved",
        "hdr": "raw integrated transport RGB + original coverage A, no gain, normalization or dilation",
        "projection": "upper hemisphere azimuthal equidistant; uv=.5+acos(z)/pi*(y,-x)/length(xy)"}
    # UE KismetRenderingLibrary.cpp:441 returns raw RGBA8 bytes as floats,
    # while the FP16 capture stats are already linear values in [0,1].
    STATE["stats"]["Packed"] = {key: [v/255.0 for v in values]
                                 for key, values in _stats(encoded).items()}
    outputs = {}
    STATE["outputs"] = outputs
    if STATE["keep_hdr"]:
        outputs["HDR"] = _save_texture(master, "Static_HDR", unreal.TextureCompressionSettings.TC_HDR)
    outputs["Packed"] = _save_texture(encoded, "Static_BC7", unreal.TextureCompressionSettings.TC_BC7)
    STATE["outputs"] = outputs


def _report(success):
    report = {**status(), "settings": STATE.get("settings", {}), "packing": STATE.get("packing", {}),
        "quality": STATE.get("quality", {}), "quality_restoration": STATE.get("quality_restoration", {}),
        "accumulation_check": STATE.get("accumulation_check"),
        "elapsed_seconds": time.monotonic()-STATE.get("started", time.monotonic()),
        "encoding_power": ENCODING_POWER, "coverage_epsilon": COVERAGE_EPSILON}
    folder = Path(unreal.Paths.project_saved_dir()) / "RXSkyBaking" / STATE["name"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bake.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if success:
        # Preserve the existing HDR pipeline's latest.json and its active outputs.
        (folder.parent / "latest_static.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
