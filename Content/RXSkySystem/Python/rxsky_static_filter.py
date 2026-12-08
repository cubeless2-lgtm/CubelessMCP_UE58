"""Offline, coverage-aware edge filtering of a completed RX raw HDR bake.

All work uses native textures/materials. No actors, tick callbacks or global
renderer settings are changed. The original capture remains immutable.
"""
import json
import math
import re
from pathlib import Path

import unreal
import rxsky_baking as base
import rxsky_static_capture as capture


def filter_bake(source_name, name, radius_texels=2.0):
    if capture.active() or base._tick is not None:
        raise RuntimeError("Finish the active bake before filtering")
    import rxsky_native_capture
    if rxsky_native_capture.active():
        raise RuntimeError("Finish the active native bake before filtering")
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("Use a fresh alphanumeric output name")
    if isinstance(radius_texels, bool) or not math.isfinite(radius_texels) or not 0 < radius_texels <= 4:
        raise ValueError("radius_texels must be finite and in (0,4]")
    report = json.loads(base._bake_report_path(source_name).read_text(encoding="utf-8"))
    if report.get("status") != "complete" or not report.get("restoration", {}).get("ok"):
        raise RuntimeError("A completed, restored raw capture is required")
    folder = base.ROOT + "/Bakes/" + name
    saved = Path(unreal.Paths.project_saved_dir()) / "RXSkyBaking" / name
    if unreal.EditorAssetLibrary.does_directory_exist(folder) or saved.exists():
        raise RuntimeError("Refusing to overwrite an existing bake")
    path = report["outputs"]["HDR"]
    if not path.startswith(base.ROOT + "/Bakes/" + source_name + "/"):
        raise ValueError("Raw HDR must belong to the selected source bake")
    source = unreal.load_asset(path)
    size = report["settings"]["resolution"]
    if not isinstance(source, unreal.Texture2D) or size not in (1024, 2048):
        raise ValueError("Expected an owned 1K or 2K HDR texture")
    if source.blueprint_get_size_x() != size or source.blueprint_get_size_y() != size:
        raise ValueError("Source size differs from its report")
    if source.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_HDR:
        raise ValueError("Filter the raw HDR, not the compressed runtime texture")
    scale = float(report["normalization_scale"])
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Invalid normalization scale")
    probe = _render(folder, "Residency", "uint w,h; Source.GetDimensions(w,h); return float4(w,h,0,1);", source, 1, False)
    dimensions = unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), probe, 0, 0, normalize=False)
    if int(dimensions.r) != size or int(dimensions.g) != size:
        raise RuntimeError("Raw HDR is not fully resident; request source.set_force_mip_levels_to_be_resident before filtering")
    code = """
uint w,h; Source.GetDimensions(w,h); float2 texel=1.0/float2(w,h);
float4 center=Texture2DSampleLevel(Source,SourceSampler,UV,0);
float weights[5]={1,4,6,4,1}; float4 filtered=0;
[unroll] for(int y=-2;y<=2;y++) [unroll] for(int x=-2;x<=2;x++) {
 float4 p=Texture2DSampleLevel(Source,SourceSampler,UV+float2(x,y)*texel*RADIUS,0);
 filtered+=p*weights[x+2]*weights[y+2]/256.0;
}
// Filter integrated light and coverage together before unassociation. Preserve
// dense interior detail; feather low-coverage edges without a hard alpha cut.
float blend=1-smoothstep(.35,.95,saturate(center.a));
return max(lerp(center,filtered,blend),0);
""".replace("RADIUS", format(radius_texels, ".17g"))
    raw = _render(folder, "FilteredHDR", code, source, size, False)
    raw_stats = capture._stats(raw)
    if not all(math.isfinite(v) for row in raw_stats.values() for v in row):
        raise RuntimeError("Non-finite filtered values")
    if raw_stats["max"][3] <= .05 or raw_stats["min"][3] > .05 or raw_stats["max"][3] > 1.01:
        raise RuntimeError("Expected nonconstant coverage containing clear sky and clouds")
    encode = """
float4 p=Texture2DSampleLevel(Source,SourceSampler,UV,0);
float3 conditional=max(p.rgb,0)/max(p.a,.005);
return float4(pow(saturate(conditional/SCALE),.75),saturate(p.a));
""".replace("SCALE", format(scale, ".17g"))
    encoded = _render(folder, "Encode", encode, raw, size, True)
    outputs = {"HDR": _save(raw, folder, name, "HDR", unreal.TextureCompressionSettings.TC_HDR),
               "Packed": _save(encoded, folder, name, "BC7", unreal.TextureCompressionSettings.TC_BC7)}
    result = {"name": name, "folder": folder, "status": "complete", "restoration": {"ok": True, "errors": []},
              "outputs": outputs, "normalization_scale": scale,
              "settings": {"resolution": size, "source_bake": source_name, "source_hdr": path,
                           "method": "5x5 binomial filter of integrated RGB and coverage; dense interior preserved",
                           "radius_texels": radius_texels, "source_capture_settings": report["settings"]},
              "source_gpu_dimensions": [int(dimensions.r), int(dimensions.g)],
              "stats": {"FilteredHDR": raw_stats, "Packed": {k: [v/255 for v in row] for k,row in capture._stats(encoded).items()}},
              "scope": "Offline filter only; no new volume capture, light, actor, CVar or source asset edits"}
    saved.mkdir(parents=True)
    text = json.dumps(result, indent=2)
    (saved / "bake.json").write_text(text, encoding="utf-8")
    archive = Path(unreal.Paths.project_content_dir()) / "RXSkySystem/Baking/Bakes" / name / "bake.json"
    archive.write_text(text, encoding="utf-8")
    (saved.parent / "latest_static.json").write_text(text, encoding="utf-8")
    return result


def _render(folder, suffix, code, source, size, rgba8):
    path = folder + "/Materials/M_" + suffix
    default = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    material = base.material_custom(path, code, {"Source": ("2d", default), "UV": ("uv", None)})
    if not base.save(material):
        raise RuntimeError("Could not save the filter material")
    # All source bindings, especially intermediate render targets, stay transient.
    mid = unreal.MaterialLibrary.create_dynamic_material_instance(None, material,
        creation_flags=unreal.MIDCreationFlags.TRANSIENT)
    mid.set_texture_parameter_value("Source", source)
    target = unreal.RenderingLibrary.create_render_target2d(base.world(), size, size,
        unreal.TextureRenderTargetFormat.RTF_RGBA8 if rgba8 else unreal.TextureRenderTargetFormat.RTF_RGBA16F,
        unreal.LinearColor(0, 0, 0, 1))
    capture._draw(target, mid)
    return target


def _save(rt, folder, name, suffix, compression):
    texture = unreal.RenderingLibrary.render_target_create_static_texture2d_editor_only(rt,
        folder + "/T_" + name + "_Static_" + suffix, compression, unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    if not texture:
        raise RuntimeError("Could not create filtered output")
    for prop,value in (("srgb",False),("compression_no_alpha",False),("filter",unreal.TextureFilter.TF_TRILINEAR),
                       ("address_x",unreal.TextureAddress.TA_CLAMP),("address_y",unreal.TextureAddress.TA_CLAMP)):
        texture.set_editor_property(prop,value)
    if compression == unreal.TextureCompressionSettings.TC_BC7:
        texture.set_editor_property("never_stream",True)
        texture.set_editor_property("lossy_compression_amount",unreal.TextureLossyCompressionAmount.TLCA_NONE)
        texture.set_editor_property("compress_final",True)
    if not base.save(texture):
        raise RuntimeError("Could not save filtered output")
    return texture.get_path_name()
