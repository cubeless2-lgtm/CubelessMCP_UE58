"""Animation Sequence editor entry points. All UObject access stays on the game thread."""
from concurrent.futures import Future
import os
from pathlib import Path
import threading
import time
import traceback

import unreal as u
import cubeless_inbetween_bake as bake
import cubeless_inbetween_worker as worker

_active = None
_menu_entries = []
_marked_ranges = {}
_results_by_source = {}
last_result = None
last_error = None


def default_install():
    return Path(os.environ.get("LOCALAPPDATA", "")) / "Cubeless/MotionInbetweener/1.0.0/ml_inbetweener"


@u.uclass()
class CubelessInbetweenOptions(u.Object):
    sequence = u.uproperty(u.AnimSequence, meta={"DisplayName": "Animation Sequence"})
    start_frame = u.uproperty(int, meta={"DisplayName": "Start frame (inclusive)", "ClampMin": "0"})
    end_frame = u.uproperty(int, meta={"DisplayName": "End frame (inclusive)", "ClampMin": "1"})
    anchor_frames = u.uproperty(str, meta={"ToolTip": "Optional source poses to retain, e.g. 12, 24"})
    seed = u.uproperty(int, meta={"ClampMin": "0"})
    steps = u.uproperty(int, meta={"ClampMin": "1", "ClampMax": "100"})
    motion_feel = u.uproperty(str, meta={"ToolTip": "Auto or a preset from model_meta.json"})
    path_waypoints_cm = u.uproperty(u.Array(u.Vector), meta={"ToolTip": "Optional interior floor path points in skeletal component space, centimetres."})
    effector = u.uproperty(str, meta={"ToolTip": "Optional head, left_hand, right_hand, left_foot or right_foot target."})
    target_position_cm = u.uproperty(u.Vector, meta={"ToolTip": "Effector target in skeletal component space."})
    target_weight = u.uproperty(float, meta={"ClampMin": "0", "ClampMax": "1"})
    foot_lock = u.uproperty(bool)
    boundary_blend_frames = u.uproperty(int, meta={"ClampMin": "0"})
    device = u.uproperty(str, meta={"ToolTip": "auto, cpu or dml"})
    worker_directory = u.uproperty(u.DirectoryPath, meta={"ToolTip": "Extracted ml_inbetweener folder"})
    output_folder = u.uproperty(str, meta={"ToolTip": "Optional /Game folder. Empty places the copy beside the source."})


def _idle_editor():
    if u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("End PIE before generating an animation.")


def start(clip, first, last, *, pins=(), seed=42, steps=20, style="Auto", foot_lock=True,
          margin=3, device="auto", folder="", install=None, preview=True,
          path_points=(), effector="", target_cm=(0, 0, 0), target_weight=1.0):
    global _active, last_error, last_result
    _idle_editor()
    if _active:
        raise RuntimeError("A motion generation job is already running.")
    if device not in ("auto", "cpu", "dml") or not 1 <= steps <= 100 or seed < 0:
        raise ValueError("Check the device, steps (1..100) and seed (zero or greater).")
    job = bake.prepare(clip, first, last, pins, margin)
    options = dict(frames=job["samples"], steps=steps, seed=seed, device=device,
                   style=style.strip() if style.strip().lower() not in ("auto", "") else "None",
                   foot_ik=foot_lock)
    if path_points:
        anchors = job["anchors"]
        initial = anchors[0][1][0]["pelvis"]
        final = anchors[-1][1][0]["pelvis"]
        points = [[-y/100, x/100] for x, y, _ in path_points]
        options["path_curve"] = {"points_xz_m": [[initial[0], initial[2]], *points, [final[0], final[2]]]}
    if effector:
        if effector not in ("head", "left_hand", "right_hand", "left_foot", "right_foot"):
            raise ValueError("Choose head, left_hand, right_hand, left_foot or right_foot.")
        x, y, z = target_cm
        options["handles"] = [dict(effector=effector, world_pos_m=[-y/100,z/100,x/100],
                                   weight=target_weight, frame_start=2, frame_end=job["samples"]-1)]
    # Only native Python data crosses this boundary.
    future = Future()
    def run():
        try:
            future.set_result(worker.generate(install or default_install(), bake.MAPPING, job["reference"],
                                              job["anchors"], options))
        except Exception as exc:
            future.set_exception(exc)
    last_error = last_result = None
    baking = None
    def advance():
        global _active, last_error, last_result
        nonlocal baking
        try:
            _idle_editor()
            data, provider, elapsed = future.result()
            if baking is None:
                baking = bake.bake_steps(clip, job, data, folder)
            deadline = time.perf_counter() + 0.008
            try:
                while time.perf_counter() < deadline:
                    next(baking)
                return
            except StopIteration as finished:
                out = finished.value
            last_result = out.get_path_name()
            _results_by_source[clip.get_path_name()] = last_result
            u.log(f"Motion Inbetweener saved {last_result} ({provider}, inference {elapsed:.0f} ms)")
            if preview:
                u.EditorAssetLibrary.sync_browser_to_objects([last_result])
                u.get_editor_subsystem(u.AssetEditorSubsystem).open_editor_for_assets([out])
        except Exception as exc:
            last_error = str(exc)
            u.log_error(traceback.format_exc())
            if baking is not None:
                baking.close()
            if preview:
                u.EditorDialog.show_message("Motion Inbetweener", last_error, u.AppMsgType.OK)
        u.unregister_slate_post_tick_callback(_active)
        _active = None
    advancing = False
    def poll(_delta):
        nonlocal advancing
        # Asset duplication, saving and dialogs can pump nested Slate ticks.
        if advancing or not future.done():
            return
        advancing = True
        try:
            advance()
        finally:
            advancing = False
    _active = u.register_slate_post_tick_callback(poll)
    threading.Thread(target=run, daemon=True, name="MotionInbetweener").start()
    u.log(f"Motion Inbetweener generating frames {first}..{last} of {clip.get_name()}")


@u.uclass()
class CubelessInbetweenMenu(u.ToolMenuEntryScript):
    @u.ufunction(override=True)
    def execute(self, context):
        try:
            _idle_editor()
            toolkit = context.find_by_class(u.AssetEditorToolkitMenuContext)
            assets = toolkit.get_editing_objects() if toolkit else u.EditorUtilityLibrary.get_selected_assets()
            clip = next((a for a in assets if isinstance(a, u.AnimSequence)), None)
            options = CubelessInbetweenOptions()
            if clip:
                options.sequence = clip
            first, last = _marked_ranges.get(clip.get_path_name(), (None, None)) if clip else (None, None)
            options.start_frame = first if first is not None else 0
            default_end = min(options.start_frame+30, clip.data_model_interface.get_number_of_keys()-1) if clip else 30
            options.end_frame = last if last is not None else default_end
            options.seed, options.steps, options.boundary_blend_frames = 42, 20, 3
            options.motion_feel, options.foot_lock, options.device = "Auto", True, "auto"
            options.target_weight = 1.0
            options.worker_directory = u.DirectoryPath(path=str(default_install()))
            if u.EditorDialog.show_object_details_view("Generate Inbetween Motion", options):
                pins = [int(x.strip()) for x in options.anchor_frames.split(",") if x.strip()]
                start(options.sequence, options.start_frame, options.end_frame, pins=pins,
                      seed=options.seed, steps=options.steps, style=options.motion_feel,
                      foot_lock=options.foot_lock, margin=options.boundary_blend_frames,
                      device=options.device.strip().lower(), install=options.worker_directory.path,
                      folder=options.output_folder.strip(),
                      path_points=[v.to_tuple() for v in options.path_waypoints_cm],
                      effector=options.effector.strip().lower(), target_cm=options.target_position_cm.to_tuple(),
                      target_weight=options.target_weight)
        except Exception as exc:
            u.EditorDialog.show_message("Motion Inbetweener", str(exc), u.AppMsgType.OK)


@u.uclass()
class CubelessInbetweenMark(u.ToolMenuEntryScript):
    mark_end = u.uproperty(bool)

    @u.ufunction(override=True)
    def execute(self, context):
        persona = context.find_by_class(u.PersonaToolMenuContext)
        clip = persona.get_animation_asset() if persona else None
        component = persona.get_preview_mesh_component() if persona else None
        if not isinstance(clip, u.AnimSequence) or not component:
            return
        rate = clip.data_model_interface.get_frame_rate()
        frame = round(component.get_position()*rate.numerator/rate.denominator)
        span = _marked_ranges.setdefault(clip.get_path_name(), [None, None])
        span[int(self.mark_end)] = min(max(0,frame), clip.data_model_interface.get_number_of_keys()-1)
        u.log(f"Motion Inbetweener range for {clip.get_name()}: {span}")


def compare_at(clip, seconds):
    source_path = u.EditorAssetLibrary.get_metadata_tag(clip, "MotionInbetweener.Source")
    path = _results_by_source.get(clip.get_path_name()) or source_path
    if not path or not u.EditorAssetLibrary.does_asset_exist(path):
        raise ValueError("Open a generated take or its source after generation.")
    other = u.load_asset(path)
    if source_path == path:
        _results_by_source[path] = clip.get_path_name()
    if not u.get_editor_subsystem(u.AssetEditorSubsystem).open_editor_for_assets([other]):
        raise RuntimeError("Could not open the comparison sequence.")
    for component in u.ObjectIterator(u.DebugSkelMeshComponent):
        player = component.get_anim_instance()
        if isinstance(player, u.AnimPreviewInstance) and player.get_animation_asset() == other:
            player.set_playing(False)
            player.set_position(seconds, False)
            return other
    raise RuntimeError("The comparison sequence opened but its preview player is not ready.")


@u.uclass()
class CubelessInbetweenCompare(u.ToolMenuEntryScript):
    @u.ufunction(override=True)
    def execute(self, context):
        persona = context.find_by_class(u.PersonaToolMenuContext)
        if persona:
            try:
                compare_at(persona.get_animation_asset(), persona.get_preview_mesh_component().get_position())
            except Exception as exc:
                u.EditorDialog.show_message("Motion Inbetweener", str(exc), u.AppMsgType.OK)


def register_menu():
    menus = u.ToolMenus.get()
    if _menu_entries:
        return
    for menu_name in ("AssetEditor.AnimationEditor.MainMenu.Asset", "LevelEditor.MainMenu.Tools"):
        menu = menus.extend_menu(menu_name)
        if menu_name.startswith("AssetEditor."):
            compare = CubelessInbetweenCompare()
            compare.init_entry("CubelessMotionInbetweener", menu_name, "Animation", "InbetweenCompare",
                               "Compare Source / Inbetween", "Open the other take at this frame.")
            menu.add_menu_entry_object(compare)
            _menu_entries.append(compare)
            for is_end, label in ((False, "Start"), (True, "End")):
                mark = CubelessInbetweenMark()
                mark.mark_end = is_end
                mark.init_entry("CubelessMotionInbetweener", menu_name, "Animation", "InbetweenMark" + label,
                                "Mark Inbetween " + label, "Use the current animation frame.")
                menu.add_menu_entry_object(mark)
                _menu_entries.append(mark)
        entry = CubelessInbetweenMenu()
        entry.init_entry("CubelessMotionInbetweener", menu_name, "Animation", "GenerateInbetween",
                         "Generate Inbetween Motion…", "Generate a new animation between frame anchors.")
        menu.add_menu_entry_object(entry)
        _menu_entries.append(entry)
    menus.refresh_all_widgets()
