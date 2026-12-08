"""NativeBaseline offline capture: linear 2K faces, eight samples, 1K/2K RX data.

All authored assets are new RXSkyBaking assets. Scene and quality changes are
temporary. This module has no import-time editor side effects.
"""
import json
import math
import re
import sys
import time
from pathlib import Path

import unreal
import rxsky_baking as base
import rxsky_bake_quality as quality
import rxsky_native_bake as materials

STATE = {"status": "idle"}
_tick = None
_advancing = False
_OBJECT_KEYS = ("cloud", "source", "prepared", "light", "light_actor", "rotation",
                "color", "face_actor", "face_capture", "faces", "raw", "projector",
                "accumulator", "targets")


def active():
    return _tick is not None or STATE.get("status") == "running"


def status():
    return {k: STATE[k] for k in ("status", "name", "folder", "phase", "index",
        "face_index", "sample", "captures", "error", "outputs", "stats", "restoration") if k in STATE}


def _rt(size):
    return unreal.RenderingLibrary.create_render_target2d(base.world(), size, size,
        unreal.TextureRenderTargetFormat.RTF_RGBA16F, unreal.LinearColor(0, 0, 0, 1))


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


def _accumulator():
    path = base.ROOT + "/Materials/M_RXSkyBaking_Accumulate8"
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        default = unreal.load_asset(base.ROOT + "/Textures/T_RXSkyBaking_VolumeSculpt02_Positive")
        if not default:
            default = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
        mat = base.material_custom(path,
            "return float4(Texture2DSampleLevel(Source,SourceSampler,UV,0).rgb/8.0,0);",
            {"Source": ("2d", default), "UV": ("uv", None)})
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        unreal.MaterialEditingLibrary.recompile_material(mat)
        base.save(mat)
    return unreal.MaterialLibrary.create_dynamic_material_instance(base.world(), unreal.load_asset(path))


def check_accumulation():
    """GPU check of additive averaging, including a repeated render-target source."""
    src, dst, mat = _rt(16), _rt(16), _accumulator()
    unreal.RenderingLibrary.clear_render_target2d(base.world(), src, unreal.LinearColor(1, .5, .25, 1))
    unreal.RenderingLibrary.clear_render_target2d(base.world(), dst, unreal.LinearColor(0, 0, 0, 1))
    mat.set_texture_parameter_value("Source", src)
    for _ in range(quality.FACE_SAMPLES):
        unreal.RenderingLibrary.draw_material_to_render_target(base.world(), dst, mat)
    c = unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), dst, 8, 8, normalize=False)
    result = [c.r, c.g, c.b]
    if any(abs(a-b) > .002 for a, b in zip(result, [1, .5, .25])):
        raise RuntimeError("GPU accumulation check failed: " + str(result))
    return result


def bake(name, output_resolution=1024):
    global _tick
    if type(output_resolution) is not int or output_resolution not in (1024, 2048, 4096):
        raise ValueError("RX output resolution must be 1024, 2048 or 4096")
    base.require_bake_map()
    static = sys.modules.get("rxsky_static_capture")
    if active() or base._tick is not None or (static and static.active()):
        raise RuntimeError("A cloud bake is already running")
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("Use letters, numbers and underscores in the bake name")
    folder = base.ROOT + "/Bakes/" + name
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        raise RuntimeError("Use a new bake name: " + folder)
    cloud = base.cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent)
    source = cloud.get_editor_property("material")
    lights = [a for a in base.actors() if isinstance(a, unreal.DirectionalLight)]
    if len(lights) != 1:
        raise RuntimeError("Exactly one directional light is required")
    cameras = [a for a in base.actors() if a.get_actor_label() == "RXSkyBaking_ReviewCamera"]
    if len(cameras) != 1:
        raise RuntimeError("The baking review camera is required")
    origin = cameras[0].get_actor_location()
    light_actor = lights[0]
    light = light_actor.get_component_by_class(unreal.DirectionalLightComponent)
    before = quality.snapshot(cloud)
    atmosphere = quality._read_cvar("r.SkyAtmosphere", "int")
    STATE.clear()
    STATE.update(status="running", name=name, folder=folder, phase="prepare", index=0,
        face_index=0, sample=0, captures=0, resolution=output_resolution, cloud=cloud, source=source,
        light=light, light_actor=light_actor, rotation=light_actor.get_actor_rotation(),
        intensity=light.get_editor_property("intensity"), color=light.get_editor_property("light_color"),
        quality_before=before, atmosphere_before=atmosphere, targets={}, stats={},
        started=time.monotonic())
    try:
        STATE["accumulation_check"] = check_accumulation()
        prepared = materials.prepare(source, folder)
        STATE["prepared"] = prepared
        applied = quality.apply(cloud, profile=prepared.get("quality_profile", "native"))
        STATE["quality"] = applied
        quality._write_cvar("r.SkyAtmosphere", "int", 0)
        if quality._read_cvar("r.SkyAtmosphere", "int") != 0:
            raise RuntimeError("Sky background suppression failed")
        actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            unreal.SceneCapture2D, origin, transient=True)
        STATE["face_actor"] = actor
        actor.set_actor_label("RXSkyBaking_TransientHQCapture")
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
        projector = unreal.MaterialLibrary.create_dynamic_material_instance(base.world(), base.setup_face_projector())
        for i, target in enumerate(STATE["faces"]):
            projector.set_texture_parameter_value("F" + str(i), target)
        STATE["projector"] = projector
        STATE["accumulator"] = _accumulator()
        STATE["accumulator"].set_texture_parameter_value("Source", STATE["raw"])
        STATE["settings"] = {
            "resolution": STATE["resolution"], "face_resolution": quality.FACE_RESOLUTION,
            "samples_per_face": quality.FACE_SAMPLES, "averaging": "linear RGB additive mean of eight actual captures",
            "capture_origin": [origin.x, origin.y, origin.z], "capture_origin_source": cameras[0].get_path_name(),
            "source_material": source.get_path_name(), "source_parameters": prepared["source_parameters"],
            "bake_materials": prepared["paths"], "quality": applied["readback"],
            "cloud_layer": {p: cloud.get_editor_property(p) for p in
                ("layer_bottom_altitude", "layer_height", "tracing_max_distance", "planet_radius")},
            "transport_octaves": prepared["transport_octaves"], "coverage_octaves": 0, "sky_atmosphere": 0,
            "persistent_capture_state": True, "capture_source": "SCS_SCENE_COLOR_HDR"}
        light.set_intensity(1)
        light.set_light_color(unreal.LinearColor(1, 1, 1, 1))
        STATE.update(phase="configure", deadline=time.monotonic() + 2)
        _tick = unreal.register_slate_post_tick_callback(_advance)
        unreal.log("RXSkyBaking HQ started: " + name)
        return status()
    except Exception as exc:
        STATE.update(status="failed", error=str(exc))
        _restore()
        _report(False)
        raise


def _restore():
    global _tick
    errors = []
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
                raise RuntimeError("Editor refused to destroy the temporary capture actor")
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
            name, az, el, coverage = base.PASSES[STATE["index"]]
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
            unreal.RenderingLibrary.draw_material_to_render_target(base.world(),
                STATE["faces"][STATE["face_index"]], STATE["accumulator"])
            # Flush the capture+accumulation before reusing the raw source target.
            unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(),
                STATE["faces"][STATE["face_index"]], 0, 0, normalize=False)
            STATE["sample"] += 1
            STATE["captures"] += 1
            if STATE["sample"] < quality.FACE_SAMPLES:
                STATE["phase"] = "capture"
            else:
                STATE["face_index"] += 1
                STATE["phase"] = "face" if STATE["face_index"] < len(base.FACES) else "project"
        elif phase == "project":
            name = base.PASSES[STATE["index"]][0]
            rt = _rt(STATE["resolution"])
            base._draw(rt, STATE["projector"])
            stats = _stats(rt)
            if not all(math.isfinite(v) for row in stats.values() for v in row):
                raise RuntimeError("Non-finite capture: " + name)
            if name == "Coverage" and (stats["max"][0] <= .001 or stats["max"][0] > 1.03 or stats["min"][0] > .05):
                raise RuntimeError("Coverage must include clear sky and bounded clouds: " + str(stats))
            STATE["targets"][name], STATE["stats"][name] = rt, stats
            unreal.log("RXSkyBaking HQ " + name + ": " + str(stats["mean"]))
            STATE["index"] += 1
            STATE["phase"] = "configure" if STATE["index"] < len(base.PASSES) else "pack"
        elif phase == "pack":
            _pack()
            _restore()
            STATE["status"] = "complete" if STATE["restoration"]["ok"] else "failed"
            _report(STATE["status"] == "complete")
            unreal.log("RXSkyBaking HQ " + STATE["status"] + ": " + STATE["folder"])
    except Exception as exc:
        STATE.update(status="failed", error=str(exc))
        _restore()
        _report(False)
        unreal.log_error("RXSkyBaking HQ failed: " + str(exc))
    finally:
        _advancing = False


def _pack():
    outputs = {}
    for suffix, names in (("Positive", {"R": "PX", "G": "PY", "B": "PZ", "A": "Coverage"}),
        ("Negative", {"R": "NX", "G": "NY", "B": "NZ", "A": "H0", "H1": "H1", "H2": "H2", "H3": "H3"})):
        mat = unreal.MaterialLibrary.create_dynamic_material_instance(base.world(),
            unreal.load_asset(base.ROOT + "/Materials/M_RXSkyBaking_Pack" + suffix))
        for parameter, target in names.items():
            mat.set_texture_parameter_value(parameter, STATE["targets"][target])
        rt = _rt(STATE["resolution"])
        base._draw(rt, mat)
        stats = _stats(rt)
        if not all(math.isfinite(v) for row in stats.values() for v in row):
            raise RuntimeError("Non-finite packed texture: " + suffix)
        STATE["stats"][suffix] = stats
        path = STATE["folder"] + "/T_" + STATE["name"] + "_" + suffix
        tex = unreal.RenderingLibrary.render_target_create_static_texture2d_editor_only(rt, path,
            unreal.TextureCompressionSettings.TC_HDR, unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        if not tex:
            raise RuntimeError("Texture creation failed: " + path)
        for prop, value in (("srgb", False), ("address_x", unreal.TextureAddress.TA_CLAMP),
                            ("address_y", unreal.TextureAddress.TA_CLAMP)):
            tex.set_editor_property(prop, value)
        unreal.EditorAssetLibrary.set_metadata_tag(tex, "RXSkyBaking.Settings", json.dumps(STATE["settings"]))
        if not base.save(tex):
            raise RuntimeError("Texture save failed: " + path)
        outputs[suffix] = tex.get_path_name()
    STATE["outputs"] = outputs


def _report(success):
    report = {**status(), "settings": STATE.get("settings", {}),
        "quality": STATE.get("quality", {}), "quality_restoration": STATE.get("quality_restoration", {}),
        "accumulation_check": STATE.get("accumulation_check"),
        "elapsed_seconds": time.monotonic()-STATE.get("started", time.monotonic()),
        "transport_gain": 4, "phase_g": 0, "scatter_octaves": STATE.get("settings", {}).get("transport_octaves"),
        "projection": "RX hemisphere azimuthal equidistant; uv=.5+acos(z)/pi*(y,-x)/length(xy)",
        "negative_alpha": "mean of four horizon directional captures * transport_gain"}
    folder = Path(unreal.Paths.project_saved_dir()) / "RXSkyBaking" / STATE["name"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bake.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if success:
        (folder.parent / "latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
