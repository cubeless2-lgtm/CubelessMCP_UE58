"""Package a completed native RX pair for the Cubeless RXSkySystem preview.

Editor-only processing; outputs retain the original RX ring/pole/horizon
channel contract and use native Texture2D assets. No scene or CVar mutation.
"""
import json
import math
import re
from pathlib import Path

import unreal
import rxsky_baking as base
import rxsky_native_capture as capture
import rxsky_static_filter as filtering

ROOT = "/Game/RXSkySystem/Cubeless"
SOURCE_NAME = "Cubeless_RXPair2K_20260914"
AUTHORING = base.ROOT + "/Bakes/" + SOURCE_NAME + "/RXPackaging"


def _package_root(source_name):
    if not isinstance(source_name, str) or not re.fullmatch(r"[A-Za-z0-9_]+", source_name):
        raise ValueError("Use an alphanumeric bake name")
    return ROOT if source_name == SOURCE_NAME else ROOT + "/Rebakes/" + source_name


def _report_path(source_name):
    return Path(unreal.Paths.project_content_dir()) / (_package_root(source_name)[6:] + "/package.json")


def package(source_name=SOURCE_NAME, output_name=None, filter_profile="legacy"):
    """Package a fresh capture in its owned versioned folder."""
    if filter_profile not in ("legacy", "detail"):
        raise ValueError("Unknown RX packaging filter profile")
    package_name = source_name if output_name is None else output_name
    root = _package_root(package_name)
    _package_root(source_name)
    authoring = base.ROOT + "/Bakes/" + source_name + "/RXPackaging"
    if output_name is not None:
        authoring += "/" + package_name
    import rxsky_static_capture
    if capture.active() or rxsky_static_capture.active() or base._tick is not None:
        raise RuntimeError("Complete the capture before packaging")
    report = json.loads(base._bake_report_path(source_name).read_text(encoding="utf-8"))
    if report.get("status") != "complete" or not report.get("restoration", {}).get("ok"):
        raise RuntimeError("Capture must be complete with verified restoration")
    resolution = report["settings"]["resolution"]
    if type(resolution) is not int or resolution not in (2048, 4096) or report.get("transport_gain") != 4:
        raise RuntimeError("Expected a 2K or 4K, gain-four native pair")
    folder = root + "/Textures"
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        raise RuntimeError("Refusing to overwrite an existing RX package")
    sources = {}
    for suffix in ("Positive", "Negative"):
        path = report["outputs"][suffix]
        if not path.startswith(base.ROOT + "/Bakes/" + source_name + "/"):
            raise RuntimeError("Capture output is outside the selected bake")
        source = unreal.load_asset(path)
        if not isinstance(source, unreal.Texture2D):
            raise RuntimeError("Expected captured Texture2D")
        probe = filtering._render(authoring, "Residency" + suffix,
            "uint w,h; Source.GetDimensions(w,h); return float4(w,h,0,1);", source, 1, False)
        c = unreal.RenderingLibrary.read_render_target_raw_pixel(base.world(), probe, 0, 0, normalize=False)
        if int(c.r) != resolution or int(c.g) != resolution:
            raise RuntimeError("Request full GPU mip residency before packaging " + suffix)
        sources[suffix] = source
    outputs, stats = {}, {}
    for suffix, source in sources.items():
        code = """
uint w,h; Source.GetDimensions(w,h); float2 texel=1.0/float2(w,h);
float4 center=Texture2DSampleLevel(Source,SourceSampler,UV,0);
float coverage=Texture2DSampleLevel(Coverage,CoverageSampler,UV,0).a;
float weights[5]={1,4,6,4,1}; float4 filtered=0;
[unroll] for(int y=-2;y<=2;y++) [unroll] for(int x=-2;x<=2;x++) {
 filtered+=Texture2DSampleLevel(Source,SourceSampler,UV+float2(x,y)*texel*2,0)
           *weights[x+2]*weights[y+2]/256.0;
}
// Both packs use POSITIVE alpha as coverage. Negative alpha is lighting.
// Preserve integrated transport and the original gain; no unassociation.
float blend=1-smoothstep(.35,.95,saturate(coverage));
return max(lerp(center,filtered,blend),0);
"""
        if filter_profile == "detail":
            code = """
uint w,h; Source.GetDimensions(w,h); float2 texel=1.0/float2(w,h);
float4 center=Texture2DSampleLevel(Source,SourceSampler,UV,0);
float coverage=Texture2DSampleLevel(Coverage,CoverageSampler,UV,0).a;
float weights[3]={1,2,1}; float4 filtered=0; float total=0;
// Compact, coverage-aware filter: identical weights for all eight channels.
// Never sharpen or unassociate the premultiplied transport at thin boundaries.
[unroll] for(int y=-1;y<=1;y++) [unroll] for(int x=-1;x<=1;x++) {
 float2 offset=float2(x,y)*texel;
 float neighborCoverage=Texture2DSampleLevel(Coverage,CoverageSampler,UV+offset,0).a;
 float difference=(neighborCoverage-coverage)/max(.025,coverage*.12);
 float weight=weights[x+1]*weights[y+1]*exp2(-difference*difference);
 filtered+=Texture2DSampleLevel(Source,SourceSampler,UV+offset,0)*weight;
 total+=weight;
}
float blend=.45*(1-smoothstep(.35,.95,saturate(coverage)));
return max(lerp(center,filtered/max(total,.00001),blend),0);
"""
        default = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
        parent = base.material_custom(authoring + "/M_Package" + suffix, code,
            {"Source": ("2d", default), "Coverage": ("2d", default), "UV": ("uv", None)})
        if not base.save(parent):
            raise RuntimeError("Could not save packaging material")
        mid = unreal.MaterialLibrary.create_dynamic_material_instance(None, parent,
            creation_flags=unreal.MIDCreationFlags.TRANSIENT)
        mid.set_texture_parameter_value("Source", source)
        mid.set_texture_parameter_value("Coverage", sources["Positive"])
        rt = capture._rt(resolution)
        base._draw(rt, mid)
        stats[suffix] = capture._stats(rt)
        if not all(math.isfinite(v) for row in stats[suffix].values() for v in row):
            raise RuntimeError("Non-finite RX channels")
        texture = unreal.RenderingLibrary.render_target_create_static_texture2d_editor_only(rt,
            folder + "/T_Cubeless_CloudLight_" + suffix,
            unreal.TextureCompressionSettings.TC_HDR, unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        if not texture:
            raise RuntimeError("Could not create RX texture")
        for prop, value in (("srgb", False), ("compression_no_alpha", False),
                ("filter", unreal.TextureFilter.TF_TRILINEAR), ("never_stream", True),
                ("address_x", unreal.TextureAddress.TA_CLAMP), ("address_y", unreal.TextureAddress.TA_CLAMP)):
            texture.set_editor_property(prop, value)
        if not unreal.EditorAssetLibrary.save_loaded_asset(texture):
            raise RuntimeError("Could not save RX texture")
        outputs[suffix] = texture.get_path_name()
    result = {"status": "complete", "outputs": outputs, "source_bake": source_name,
        "resolution": resolution, "transport_gain": 4, "phase_g": 0, "stats": stats,
        "channels": {"Positive": ["azimuth 0 elevation 20", "azimuth 90 elevation 20", "zenith", "coverage"],
            "Negative": ["azimuth 180 elevation 20", "azimuth 270 elevation 20", "nadir", "mean of four horizon directions"]},
        "filter_profile": filter_profile,
        "filter": ("3x3 coverage-aware, 1-texel spacing, maximum 45% blend; shared weights for all eight channels"
                   if filter_profile == "detail" else
                   "5x5 binomial, 2-texel spacing, Positive-alpha edge weight shared by all eight channels")}
    path = _report_path(package_name)
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def apply(source_name=SOURCE_NAME):
    """Connect only the owned material instances; source RX assets stay intact."""
    root = _package_root(source_name)
    path = _report_path(source_name)
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("status") != "complete":
        raise RuntimeError("A completed package is required")
    for suffix, names in (("Clouds", ("Positive", "Negative")), ("CloudShadow", ("Positive",))):
        mi = unreal.load_asset(ROOT + "/Materials/MI_Cubeless_" + suffix)
        for name in names:
            texture = unreal.load_asset(report["outputs"][name])
            if not texture or not texture.get_path_name().startswith(root + "/Textures/"):
                raise RuntimeError("Unexpected packaged texture")
            unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi, name, texture)
        if suffix == "Clouds":
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "BakeAnisotropy", 0)
        unreal.MaterialEditingLibrary.update_material_instance(mi)
        if not unreal.EditorAssetLibrary.save_loaded_asset(mi):
            raise RuntimeError("Could not save owned instance")
    return report["outputs"]
