"""Editor synchronization for the native Cubeless cloud layout.

Loaded by an Editor Utility Object using Unreal's PythonScriptPlugin. Game
Blueprints do not import or reference this editor module. Never retain UObjects
between calls: all cached values below are strings, numbers, and tuples.
"""
from __future__ import annotations

import unreal

BASE = "/Game/RXSkySystem/CloudAuthoring/VolumetricCloud/LiveEditing"
CONTROL_CLASS = BASE + "/BP_CloudControl.BP_CloudControl_C"
MANAGER_CLASS = BASE + "/Authoring/BP_CloudLayout.BP_CloudLayout_C"
MATERIAL = BASE + "/Authoring/M_VC_CloudAuthoring"
INSTANCE = BASE + "/Authoring/MI_VC_CloudAuthoring"
CAPACITY = 32
MAX_UNIQUE_SOURCES = 20

_busy = False
_owners = {}
_last_signature = None
_last_material_signature = None
_sync_count = 0
_material_rebuilds = 0
_last_error = None


def _set_if_changed(obj, name, value):
    if obj.get_editor_property(name) != value:
        obj.set_editor_property(name, value)


def _hidden_in_editor(actor):
    # Attachment cycles are rejected by UE; bound traversal also guards damaged
    # content without holding parent actors in any persistent Python state.
    cursor = actor
    for _ in range(64):
        if not cursor:
            return False
        if cursor.is_hidden_ed():
            return True
        cursor = cursor.get_attach_parent_actor()
    return True


def _pose(actor):
    transform = actor.get_actor_transform()
    p = transform.translation
    q = transform.rotation
    s = transform.scale3d
    return (p.x, p.y, p.z, q.x, q.y, q.z, q.w, s.x, s.y, s.z)


def _assign_slots(clouds):
    occupied = {}
    sources = set()
    pending = []
    # An existing occupant wins over its newly duplicated copy. Stable saved
    # slots are also respected after opening the level in a new editor session.
    ordered = sorted(clouds, key=lambda a: (
        _owners.get(a.get_editor_property("LayoutSlot")) != a.get_path_name(),
        a.get_path_name()))
    for actor in ordered:
        source = actor.get_editor_property("SourceVolume")
        source_path = source.get_path_name() if source else None
        slot = actor.get_editor_property("LayoutSlot")
        accepted = source_path in sources or len(sources) < MAX_UNIQUE_SOURCES
        if source_path and accepted:
            sources.add(source_path)
            if 0 <= slot < CAPACITY and slot not in occupied:
                occupied[slot] = actor
                continue
        pending.append((actor, source_path, accepted))
    for actor, source_path, accepted in pending:
        slot = next((i for i in range(CAPACITY) if i not in occupied), -1) if source_path and accepted else -1
        _set_if_changed(actor, "LayoutSlot", slot)
        if slot >= 0:
            occupied[slot] = actor
        else:
            actor.call_method("DisableAuthoringSlot")
    _owners.clear()
    _owners.update({i: a.get_path_name() for i, a in occupied.items()})
    return occupied


def _bind_material(occupied):
    global _last_material_signature, _material_rebuilds
    if not occupied:
        return False
    fallback = occupied[min(occupied)].get_editor_property("SourceVolume")
    source_assets = [occupied[i].get_editor_property("SourceVolume") if i in occupied else fallback for i in range(CAPACITY)]
    signature = tuple(s.get_path_name() for s in source_assets)
    if signature == _last_material_signature:
        return False
    material = unreal.load_asset(MATERIAL)
    samples = [node for node in unreal.ObjectIterator(unreal.MaterialExpressionSparseVolumeTextureSampleParameter)
               if node.get_outer() == material]
    # Every sample has a stable artist-independent slot number in its description.
    by_slot = {int(str(node.get_editor_property("desc")).removeprefix("CloudSlot:")): node
               for node in samples if str(node.get_editor_property("desc")).startswith("CloudSlot:")}
    if set(by_slot) != set(range(CAPACITY)):
        raise RuntimeError("Cloud material slot inventory differs from its authored 32-slot contract")
    changed = False
    for slot, source in enumerate(source_assets):
        node = by_slot[slot]
        name = unreal.Name(source.get_path_name())
        if node.get_editor_property("parameter_name") != name or node.get_editor_property("sparse_volume_texture") != source:
            material.modify()
            node.modify()
            node.set_editor_property("parameter_name", name)
            node.set_editor_property("sparse_volume_texture", source)
            changed = True
    if changed:
        unreal.MaterialEditingLibrary.recompile_material(material)
        # RecompileMaterial returns while the shared cloud shader is still being
        # built. Publishing the layout at that point renders the default volume
        # material (an empty sky). UE 5.6 GetStatistics submits missing jobs and
        # calls FMaterialResource::FinishCompilation for this material only.
        unreal.MaterialEditingLibrary.get_statistics(material)
        instance = unreal.load_asset(INSTANCE)
        unreal.MaterialEditingLibrary.update_material_instance(instance)
        unreal.MaterialEditingLibrary.get_statistics(instance)
        _material_rebuilds += 1
    _last_material_signature = signature
    return changed


def sync(force=False):
    """Called by a native editor-delay pulse; does nothing during PIE/SIE."""
    global _busy, _last_signature, _sync_count, _last_error
    if _busy:
        return
    _busy = True
    try:
        editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if editor.get_game_world():
            _last_signature = None
            return
        world = editor.get_editor_world()
        if not world:
            _last_signature = None
            return
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        managers = [a for a in actors if a.get_class().get_path_name() == MANAGER_CLASS and a.get_editor_property("LayoutActive")]
        if len(managers) != 1:
            _last_signature = None
            return
        manager = managers[0]
        # The renderer's native billboard sits at the world origin and can fill
        # the view nearby. Cloud controls already have fixed-size pick icons.
        for icon in manager.get_components_by_class(unreal.BillboardComponent):
            if icon.get_editor_property("visible"):
                icon.set_visibility(False)
        clouds = [a for a in actors if a.get_class().get_path_name() == CONTROL_CLASS]
        occupied = _assign_slots(clouds)
        for actor in clouds:
            _set_if_changed(actor, "EditorHidden", _hidden_in_editor(actor))
        rebuilt = _bind_material(occupied)
        signature = (world.get_path_name(), manager.get_path_name(), tuple(sorted(
            (a.get_path_name(), a.get_editor_property("LayoutSlot"),
             _pose(a), a.get_editor_property("SourceVolume").get_path_name() if a.get_editor_property("SourceVolume") else "",
             a.get_editor_property("BoundsReferenceVolume").get_path_name() if a.get_editor_property("BoundsReferenceVolume") else "",
             a.get_editor_property("Density"), a.get_editor_property("EdgeCut"),
             a.get_editor_property("DetailMip"),
             a.get_editor_property("CloudEnabled"), a.get_editor_property("EditorHidden"),
             a.get_editor_property("hidden"),
             a.get_attach_parent_actor().get_path_name() if a.get_attach_parent_actor() else "")
            for a in clouds)))
        renderer = manager.get_component_by_class(unreal.VolumetricCloudComponent)
        material = renderer.get_editor_property("material")
        if force or rebuilt or signature != _last_signature or not material or material.get_path_name() != INSTANCE + ".MI_VC_CloudAuthoring":
            manager.call_method("RefreshLayout", args=(True,))
            _last_signature = signature
            _sync_count += 1
        _last_error = None
    except Exception as error:
        # A malformed source must not repeatedly flood the output log.
        message = str(error)
        if message != _last_error:
            unreal.log_error("Cubeless cloud authoring: " + message)
        _last_error = message
    finally:
        _busy = False


def diagnostics():
    return {"sync_count": _sync_count, "material_rebuilds": _material_rebuilds,
            "last_error": _last_error, "occupied_slots": dict(_owners)}
