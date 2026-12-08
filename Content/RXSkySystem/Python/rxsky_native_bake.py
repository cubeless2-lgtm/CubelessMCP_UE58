"""Create isolated transport/coverage materials for an approved native bake.

The source instance, source graph and referenced functions are read-only.
Only the two new parent materials are saved; returned MIDs are transient.
"""

import math
import re

import unreal


ROOT = "/Game/RXSkySystem/Baking"
SOURCE_PARENT = ROOT + "/Materials/M_RXSkyBaking_NativeBaseline"
SHAPE_PARENT = ROOT + "/Materials/M_RXSkyBaking_ShapeStudy"
MORPHOLOGY_PARENT = ROOT + "/Materials/M_RXSkyBaking_Morphology"
CORE_GROWTH_PARENT = ROOT + "/Materials/M_RXSkyBaking_CoreGrowth"
SUPPORTED_PARENTS = frozenset((SOURCE_PARENT, SHAPE_PARENT, MORPHOLOGY_PARENT, CORE_GROWTH_PARENT))
CLEANED_NODE = "MaterialExpressionCustom_2"
ADVANCED_NODE = "MaterialExpressionVolumetricAdvancedMaterialOutput_0"
CLEANED_DESCRIPTION = "Suppress isolated fragments, preserve supported cloud edges"
PHASE_PARAMETERS = ("PhaseG", "PhaseG2", "Phase Blend")


def is_supported_source(source):
    """Read-only routing check; graph validation remains mandatory in prepare."""
    import rxsky_cubeless_bake
    if rxsky_cubeless_bake.is_supported_source(source):
        return True
    if not isinstance(source, unreal.MaterialInstanceConstant):
        return False
    if not source.get_path_name().startswith(ROOT + "/"):
        return False
    parent = source.get_editor_property("parent")
    if not isinstance(parent, unreal.Material):
        return False
    return any(parent.get_path_name() == path + "." + path.rsplit("/", 1)[1]
               for path in SUPPORTED_PARENTS)


def _nodes(material):
    """Validate local graph identity before touching any graph connections."""
    if not isinstance(material, unreal.Material):
        raise RuntimeError("Expected a native Material parent")
    if material.get_editor_property("material_domain") != unreal.MaterialDomain.MD_VOLUME:
        raise RuntimeError("Native bake parent must have the Volume domain")
    if not material.get_editor_property("used_with_volumetric_cloud"):
        raise RuntimeError("Native bake parent must enable Volumetric Cloud usage")
    prefix = material.get_path_name() + ":"
    cleaned = unreal.find_object(None, prefix + CLEANED_NODE)
    advanced = unreal.find_object(None, prefix + ADVANCED_NODE)
    if not isinstance(cleaned, unreal.MaterialExpressionCustom):
        raise RuntimeError("Missing cleaned density node: " + prefix + CLEANED_NODE)
    if cleaned.get_editor_property("description") != CLEANED_DESCRIPTION:
        raise RuntimeError("Unexpected cleaned density node; inspect the source graph")
    if not isinstance(advanced, unreal.MaterialExpressionVolumetricAdvancedMaterialOutput):
        raise RuntimeError("Missing native volumetric advanced output: " + prefix + ADVANCED_NODE)
    mel = unreal.MaterialEditingLibrary
    extinction = mel.get_material_property_input_node(material, unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    if extinction != cleaned:
        raise RuntimeError("Final extinction is not driven by the expected cleaned density")
    if advanced.get_editor_property("multi_scattering_approximation_octave_count") != 2:
        raise RuntimeError("Expected the artist's two scattering octaves before duplication")
    return cleaned, advanced


def _parameters(source, parent):
    """Resolve inherited instance values before creating output assets."""
    mel = unreal.MaterialEditingLibrary
    scalars = {str(n): float(mel.get_material_instance_scalar_parameter_value(source, n))
               for n in mel.get_scalar_parameter_names(source)}
    vectors = {str(n): mel.get_material_instance_vector_parameter_value(source, n)
               for n in mel.get_vector_parameter_names(source)}
    textures = {str(n): mel.get_material_instance_texture_parameter_value(source, n)
                for n in mel.get_texture_parameter_names(source)}
    switches = {}
    for name in mel.get_static_switch_parameter_names(source):
        value = bool(mel.get_material_instance_static_switch_parameter_value(source, name))
        if value != bool(mel.get_material_default_static_switch_parameter_value(parent, name)):
            raise RuntimeError("A transient MID cannot preserve this static switch override: " + str(name))
        switches[str(name)] = value
    for name in PHASE_PARAMETERS:
        if name not in scalars:
            raise RuntimeError("Missing native phase parameter: " + name)
    vector_values = {name: [float(v.r), float(v.g), float(v.b), float(v.a)]
                     for name, v in vectors.items()}
    if not all(math.isfinite(v) for v in scalars.values()):
        raise RuntimeError("Source scalar parameters contain non-finite values")
    if not all(math.isfinite(v) for values in vector_values.values() for v in values):
        raise RuntimeError("Source vector parameters contain non-finite values")
    texture_paths = {}
    for name, texture in textures.items():
        path = texture.get_path_name() if texture else None
        if path and not path.startswith((ROOT + "/", "/Engine/")):
            raise RuntimeError("Source texture parameter must use owned or engine content: " + path)
        texture_paths[name] = path
    report = {
        "source": source.get_path_name(), "parent": parent.get_path_name(),
        "scalars": scalars, "vectors": vector_values, "textures": texture_paths,
        "static_switches": switches,
    }
    return scalars, vectors, textures, report


def _connect(node, prop):
    if not unreal.MaterialEditingLibrary.connect_material_property(node, "", prop):
        raise RuntimeError("Could not connect bake material property: " + str(prop))


def _mid(material, scalars, vectors, textures):
    # Null world context gives this MID a transient outer in UE 5.6, so neither
    # the module nor its returned material instances retain an editor UWorld.
    mid = unreal.MaterialLibrary.create_dynamic_material_instance(
        None, material, creation_flags=unreal.MIDCreationFlags.TRANSIENT)
    if not mid:
        raise RuntimeError("Could not create transient bake MID: " + material.get_path_name())
    for name, value in scalars.items():
        mid.set_scalar_parameter_value(name, value)
    for name, value in vectors.items():
        mid.set_vector_parameter_value(name, value)
    for name, value in textures.items():
        mid.set_texture_parameter_value(name, value)
    for name in PHASE_PARAMETERS:
        mid.set_scalar_parameter_value(name, 0.0)
    return mid


def prepare(source, folder):
    """Create fresh bake parents and transient MIDs under ``folder/Materials``.

    ``folder`` must be a new /Game/RXSkySystem/Baking/Bakes/<name> directory. Failure
    after creation deliberately leaves any partial output for inspection;
    callers must not retry by reusing that directory or deleting source assets.
    The caller owns compiling/validating rendered capture results separately.
    """
    import rxsky_cubeless_bake
    if rxsky_cubeless_bake.is_supported_source(source):
        return rxsky_cubeless_bake.prepare(source, folder)
    if not isinstance(folder, str) or not re.fullmatch(ROOT + r"/Bakes/[A-Za-z0-9_]+", folder):
        raise ValueError("Expected a new /Game/RXSkySystem/Baking/Bakes/<name> folder")
    if not isinstance(source, unreal.MaterialInstanceConstant):
        raise TypeError("Source must be a saved native MaterialInstanceConstant")
    if not source.get_path_name().startswith(ROOT + "/"):
        raise RuntimeError("Source instance must belong to RXSkyBaking")
    if not is_supported_source(source):
        raise RuntimeError("Source must directly inherit one of the explicitly supported native bake parents")
    parent = source.get_editor_property("parent")
    parent_path = parent.get_path_name().split(".", 1)[0]
    _nodes(parent)
    scalars, vectors, textures, report = _parameters(source, parent)
    library = unreal.EditorAssetLibrary
    paths = {"transport": folder + "/Materials/M_RXSkyBaking_Transport",
             "coverage": folder + "/Materials/M_RXSkyBaking_Coverage"}
    if library.does_directory_exist(folder) or any(library.does_asset_exist(p) for p in paths.values()):
        raise RuntimeError("Bake output already exists; inspect it and choose a new name: " + folder)
    if not library.make_directory(folder + "/Materials"):
        raise RuntimeError("Could not create new bake materials directory: " + folder)

    copies = {}
    for role, path in paths.items():
        copied = library.duplicate_asset(parent_path, path)
        if not copied or copied.get_path_name().split(".", 1)[0] != path:
            raise RuntimeError("Could not duplicate native bake parent: " + path)
        copies[role] = copied
    # Both duplicates must have the expected local nodes before either is edited.
    nodes = {role: _nodes(material) for role, material in copies.items()}
    mel = unreal.MaterialEditingLibrary
    for role, material in copies.items():
        cleaned, advanced = nodes[role]
        zero = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 900, 500)
        if not zero:
            raise RuntimeError("Could not create native zero input: " + paths[role])
        zero.set_editor_property("r", 0.0)
        _connect(zero, unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        if role == "transport":
            _connect(zero, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        else:
            _connect(cleaned, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            _connect(zero, unreal.MaterialProperty.MP_BASE_COLOR)
            advanced.set_editor_property("multi_scattering_approximation_octave_count", 0)
        mel.recompile_material(material)
        if not library.save_loaded_asset(material, only_if_is_dirty=False):
            raise RuntimeError("Could not save owned bake material: " + paths[role])

    return {
        "transport": _mid(copies["transport"], scalars, vectors, textures),
        "coverage": _mid(copies["coverage"], scalars, vectors, textures),
        "paths": paths, "source_parameters": report,
        "transport_octaves": 2, "coverage_octaves": 0,
    }
