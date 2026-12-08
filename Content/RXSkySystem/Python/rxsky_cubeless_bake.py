"""Freeze a reviewed Cubeless layout for the existing RX texture baker.

Source cloud assets are read-only. New native assets live under RXSkyBaking;
the frozen MPC makes the bake independent of live cloud-control actors.
"""
import math
import re

import unreal

ROOT = "/Game/RXSkySystem/Baking"
SOURCE = "/Game/RXSkySystem/CloudAuthoring/VolumetricCloud/LiveEditing/Authoring"
LAYOUT_PATTERN = ROOT + r"/Cubeless/Layouts/[A-Za-z0-9_]+/Materials"


def is_supported_source(source):
    if not isinstance(source, unreal.MaterialInstanceConstant):
        return False
    parent = source.get_editor_property("parent")
    if not isinstance(parent, unreal.Material):
        return False
    path = parent.get_path_name().split(".", 1)[0]
    folder = path.rsplit("/", 1)[0]
    return (re.fullmatch(LAYOUT_PATTERN, folder) is not None
            and path == folder + "/M_CloudSource"
            and source.get_path_name() == folder + "/MI_CloudSource.MI_CloudSource")


def _nodes(material, collection):
    if material.get_editor_property("material_domain") != unreal.MaterialDomain.MD_VOLUME:
        raise RuntimeError("Cubeless source must be a Volume material")
    if not material.get_editor_property("used_with_volumetric_cloud"):
        raise RuntimeError("Volumetric Cloud usage is required")
    samples = [n for n in unreal.ObjectIterator(unreal.MaterialExpressionSparseVolumeTextureSampleParameter)
               if n.get_outer() == material]
    slots = {str(n.get_editor_property("desc")) for n in samples}
    if len(samples) != 32 or slots != {f"CloudSlot:{i}" for i in range(32)}:
        raise RuntimeError("Expected the reviewed 32-slot Cubeless graph")
    for node in samples:
        texture = node.get_editor_property("sparse_volume_texture")
        if not isinstance(texture, unreal.StaticSparseVolumeTexture) or not texture.get_path_name().startswith("/Game/RXSkySystem/VDB/"):
            raise RuntimeError("Expected a reviewed Cloud_VDB static SVT")
    parameters = [n for n in unreal.ObjectIterator(unreal.MaterialExpressionCollectionParameter)
                  if n.get_outer() == material]
    if len(parameters) != 224 or any(n.get_editor_property("collection") != collection for n in parameters):
        raise RuntimeError("Expected all layout inputs from the frozen owned MPC")
    advanced = [n for n in unreal.ObjectIterator(unreal.MaterialExpressionVolumetricAdvancedMaterialOutput)
                if n.get_outer() == material]
    if len(advanced) != 1 or advanced[0].get_editor_property("multi_scattering_approximation_octave_count") != 1:
        raise RuntimeError("Expected the reviewed single-octave source")
    mel = unreal.MaterialEditingLibrary
    inputs = list(mel.get_inputs_for_material_expression(material, advanced[0]))
    if len(inputs) < 3 or any(inputs[:3]):
        raise RuntimeError("Expected constant source phase values")
    extinction = mel.get_material_property_input_node(material, unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    if not isinstance(extinction, unreal.MaterialExpressionMultiply) or extinction.get_name() != "MaterialExpressionMultiply_0":
        raise RuntimeError("Unexpected final Cubeless extinction; inspect before baking")
    return extinction, advanced[0], parameters


def _validate_overrides(source):
    mel = unreal.MaterialEditingLibrary
    if (list(mel.get_static_switch_parameter_names(source))
            or list(mel.get_texture_parameter_names(source))
            or list(source.get_editor_property("sparse_volume_texture_parameter_values"))):
        raise RuntimeError("Unsupported texture/SVT override or static switch; inspect the source")


def create_source(snapshot, name):
    """Create a fresh, frozen source; never overwrite a previous layout."""
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("Use a fresh alphanumeric layout name")
    folder = ROOT + "/Cubeless/Layouts/" + name + "/Materials"
    library = unreal.EditorAssetLibrary
    if library.does_directory_exist(folder.rsplit("/", 1)[0]):
        raise RuntimeError("Layout exists; reconcile before another creation")
    material = unreal.load_asset(SOURCE + "/M_VC_CloudAuthoring")
    collection = unreal.load_asset(SOURCE + "/MPC_CloudAuthoring")
    _nodes(material, collection)
    _validate_overrides(unreal.load_asset(SOURCE + "/MI_VC_CloudAuthoring"))
    for group, prop in (("scalars", "scalar_parameters"), ("vectors", "vector_parameters")):
        names = {str(p.get_editor_property("parameter_name")) for p in collection.get_editor_property(prop)}
        if names != set(snapshot[group]):
            raise RuntimeError("Snapshot parameter set differs: " + group)
        for value in snapshot[group].values():
            values = [value] if group == "scalars" else value
            if len(values) != (1 if group == "scalars" else 4) or not all(math.isfinite(v) for v in values):
                raise ValueError("Invalid snapshot values")
    paths = {"collection": folder + "/MPC_Layout", "material": folder + "/M_CloudSource",
             "instance": folder + "/MI_CloudSource"}
    frozen = library.duplicate_asset(SOURCE + "/MPC_CloudAuthoring", paths["collection"])
    if not frozen:
        raise RuntimeError("Could not duplicate layout collection")
    for group, prop in (("scalars", "scalar_parameters"), ("vectors", "vector_parameters")):
        values = list(frozen.get_editor_property(prop))
        for item in values:
            value = snapshot[group][str(item.get_editor_property("parameter_name"))]
            item.set_editor_property("default_value", value if group == "scalars" else unreal.LinearColor(*value))
        frozen.set_editor_property(prop, values)
    if not library.save_loaded_asset(frozen):
        raise RuntimeError("Could not save frozen layout")
    copied = library.duplicate_asset(SOURCE + "/M_VC_CloudAuthoring", paths["material"])
    if not copied:
        raise RuntimeError("Could not duplicate source material")
    _, _, parameters = _nodes(copied, collection)
    for node in parameters:
        node.set_editor_property("collection", frozen)
    _nodes(copied, frozen)
    unreal.MaterialEditingLibrary.recompile_material(copied)
    if not library.save_loaded_asset(copied):
        raise RuntimeError("Could not save source material")
    instance = library.duplicate_asset(SOURCE + "/MI_VC_CloudAuthoring", paths["instance"])
    if not instance:
        raise RuntimeError("Could not duplicate source instance")
    unreal.MaterialEditingLibrary.set_material_instance_parent(instance, copied)
    if not library.save_loaded_asset(instance):
        raise RuntimeError("Could not save source instance")
    return paths


def prepare(source, folder):
    """Return the same transport/coverage contract as rxsky_native_bake."""
    if not is_supported_source(source):
        raise RuntimeError("Not a frozen owned Cubeless source")
    if not isinstance(folder, str) or not re.fullmatch(ROOT + r"/Bakes/[A-Za-z0-9_]+", folder):
        raise ValueError("Expected a fresh owned bake folder")
    library = unreal.EditorAssetLibrary
    if library.does_directory_exist(folder):
        raise RuntimeError("Bake folder exists; do not overwrite or retry it")
    parent = source.get_editor_property("parent")
    source_folder = parent.get_path_name().split(".", 1)[0].rsplit("/", 1)[0]
    collection = unreal.load_asset(source_folder + "/MPC_Layout")
    if not isinstance(collection, unreal.MaterialParameterCollection):
        raise RuntimeError("Frozen layout collection is missing")
    _nodes(parent, collection)
    mel = unreal.MaterialEditingLibrary
    _validate_overrides(source)
    scalars = {str(n): float(mel.get_material_instance_scalar_parameter_value(source, n))
               for n in mel.get_scalar_parameter_names(source)}
    vectors = {str(n): mel.get_material_instance_vector_parameter_value(source, n)
               for n in mel.get_vector_parameter_names(source)}
    if not all(math.isfinite(v) for v in scalars.values()) or not all(
            math.isfinite(v) for c in vectors.values() for v in (c.r, c.g, c.b, c.a)):
        raise ValueError("Non-finite source parameters")
    paths = {role: folder + "/Materials/M_RXSkyBaking_" + role.title()
             for role in ("transport", "coverage")}
    result = {}
    for role, path in paths.items():
        material = library.duplicate_asset(parent.get_path_name().split(".", 1)[0], path)
        if not material:
            raise RuntimeError("Could not duplicate " + path)
        extinction, advanced, _ = _nodes(material, collection)
        zero = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 900, 800)
        zero.set_editor_property("r", 0.0)
        def connect(node, prop):
            if not mel.connect_material_property(node, "", prop):
                raise RuntimeError("Could not connect " + str(prop))
        connect(zero, unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        for prop in ("const_phase_g", "const_phase_g2", "const_phase_blend"):
            advanced.set_editor_property(prop, 0.0)
        advanced.set_editor_property("gray_scale_material", True)
        if role == "coverage":
            connect(extinction, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            connect(zero, unreal.MaterialProperty.MP_BASE_COLOR)
            advanced.set_editor_property("multi_scattering_approximation_octave_count", 0)
        else:
            connect(zero, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(material)
        if not library.save_loaded_asset(material):
            raise RuntimeError("Could not save " + path)
        mid = unreal.MaterialLibrary.create_dynamic_material_instance(
            None, material, creation_flags=unreal.MIDCreationFlags.TRANSIENT)
        if not mid:
            raise RuntimeError("Could not create transient bake instance")
        for name, value in scalars.items():
            mid.set_scalar_parameter_value(name, value)
        for name, value in vectors.items():
            mid.set_vector_parameter_value(name, value)
        result[role] = mid
    result.update(paths=paths, transport_octaves=1, coverage_octaves=0, quality_profile="cubeless_svt",
                  source_parameters={"source": source.get_path_name(), "parent": parent.get_path_name(),
                                     "frozen_collection": collection.get_path_name(), "scalars": scalars,
                                     "vectors": {n: [v.r, v.g, v.b, v.a] for n, v in vectors.items()},
                                     "slots": 32})
    return result
