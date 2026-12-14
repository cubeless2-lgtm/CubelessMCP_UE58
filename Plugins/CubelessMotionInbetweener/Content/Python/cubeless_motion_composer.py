"""Ordered clip and static pose pickers for the animation and level editors."""
import unreal as u
import cubeless_inbetween as ib


@u.ustruct()
class CubelessMotionClip(u.StructBase):
    transition_frames = u.uproperty(int, meta={"DisplayName": "Frames to next clip (0 = 0.5 s)", "ClampMin": "0"})
    end_frame = u.uproperty(int, meta={"DisplayName": "End frame (0 = last)", "ClampMin": "0"})
    start_frame = u.uproperty(int, meta={"ClampMin": "0"})
    sequence = u.uproperty(u.AnimSequence)


@u.ustruct()
class CubelessMotionKey(u.StructBase):
    root_position_cm = u.uproperty(u.Vector, meta={"ToolTip": "Absolute root position in output component space. Zero makes an in-place pose."})
    frames_to_next = u.uproperty(int, meta={"DisplayName": "Frames to next pose (0 = 30)", "ClampMin": "0"})
    actor = u.uproperty(u.SkeletalMeshActor, meta={"DisplayName": "Or live skeletal mesh actor", "ToolTip": "Read its current evaluated pose. Leave the animation field empty."})
    pose_name = u.uproperty(str, meta={"ToolTip": "For a Pose Asset, enter its source pose name or leave blank to use the frame index."})
    source_frame = u.uproperty(int, meta={"ClampMin": "0"})
    source = u.uproperty(u.AnimationAsset, meta={"DisplayName": "Animation Sequence or Pose Asset"})


@u.uclass()
class CubelessMotionOptions(u.Object):
    worker_directory = u.uproperty(u.DirectoryPath)
    device = u.uproperty(str, meta={"ToolTip": "auto, cpu or dml"})
    steps = u.uproperty(int, meta={"ClampMin": "1", "ClampMax": "100"})
    seed = u.uproperty(int, meta={"ClampMin": "0"})
    foot_lock = u.uproperty(bool)
    output_folder = u.uproperty(str, meta={"ToolTip": "Optional /Game path. The default is the first source folder or /Game/GeneratedMotion."})


@u.uclass()
class CubelessMultiMotionOptions(CubelessMotionOptions):
    allow_bone_only = u.uproperty(bool, meta={"DisplayName": "Allow omission of notifies and curves", "ToolTip": "Required for sources with events or curves. Sync markers are retained."})
    clips = u.uproperty(u.Array(CubelessMotionClip), meta={"TitleProperty": "Sequence", "DisplayName": "Clips in playback order", "ToolTip": "Expand and reorder before generating. The last transition value is ignored."})


@u.uclass()
class CubelessPoseMotionOptions(CubelessMotionOptions):
    poses = u.uproperty(u.Array(CubelessMotionKey), meta={"TitleProperty": "Source", "DisplayName": "Key poses in order (30 fps)", "ToolTip": "Expand to choose each pose, timing and root position. The last timing value is ignored."})


def make_options(poses, assets):
    opts = CubelessPoseMotionOptions() if poses else CubelessMultiMotionOptions()
    opts.device, opts.seed, opts.steps, opts.foot_lock = "auto", 42, 20, True
    opts.worker_directory = u.DirectoryPath(path=str(ib.default_install()))
    if poses:
        rows = []
        for asset in assets:
            if isinstance(asset, u.SkeletalMeshActor):
                row = CubelessMotionKey()
                row.actor = asset
                rows.append(row)
            elif isinstance(asset, (u.AnimSequence, u.PoseAsset)):
                row = CubelessMotionKey()
                row.source = asset
                rows.append(row)
        if len(rows) == 1 and isinstance(rows[0].source, u.AnimSequence):
            other = CubelessMotionKey()
            other.source = rows[0].source
            other.source_frame = max(0, other.source.data_model_interface.get_number_of_keys()-1)
            rows.append(other)
        opts.poses = rows + [CubelessMotionKey() for _ in range(2-len(rows))]
    else:
        rows = []
        for asset in assets:
            if isinstance(asset, u.AnimSequence):
                row = CubelessMotionClip()
                row.sequence = asset
                rows.append(row)
        opts.clips = rows + [CubelessMotionClip() for _ in range(2-len(rows))]
    return opts


def generate(opts, preview=True):
    import cubeless_motion_timeline as timeline
    ib._idle_editor()
    if ib._active:
        raise RuntimeError("A motion generation job is already running.")
    if opts.device not in ("auto", "cpu", "dml") or not 1 <= opts.steps <= 100 or opts.seed < 0:
        raise ValueError("Check device (auto/cpu/dml), steps (1..100) and seed (0 or greater).")
    settings = dict(device=opts.device, steps=opts.steps, seed=opts.seed, foot_ik=opts.foot_lock, style="None")
    if isinstance(opts, CubelessPoseMotionOptions):
        plan = timeline.pose_plan(list(opts.poses))
    else:
        plan = timeline.clip_plan(list(opts.clips), opts.allow_bone_only)
    folder = opts.output_folder.strip().rstrip("/") or plan["folder"]
    if not (folder == "/Game" or folder.startswith("/Game/")) or any(
            part in ("", ".", "..") for part in folder.split("/")[1:]) or "\\" in folder:
        raise ValueError("Choose a valid /Game output folder.")
    requests = [(plan["reference"], job["anchors"], dict(settings, frames=job["samples"]))
                for job in plan["jobs"]]
    def finish(results):
        return timeline.compose(plan, results, folder, settings["foot_ik"])
    ib._launch(opts.worker_directory.path or ib.default_install(), requests, finish, preview,
               f'{plan["name"]} ({plan["count"]} keys, {len(requests)} inference calls)', notify=preview)


@u.uclass()
class CubelessComposeMenu(u.ToolMenuEntryScript):
    pose_mode = u.uproperty(bool)

    @u.ufunction(override=True)
    def execute(self, context):
        try:
            ib._idle_editor()
            toolkit = context.find_by_class(u.AssetEditorToolkitMenuContext)
            assets = toolkit.get_editing_objects() if toolkit else u.EditorUtilityLibrary.get_selected_assets()
            if self.pose_mode and not toolkit and not any(isinstance(a, (u.AnimSequence, u.PoseAsset)) for a in assets):
                assets = u.get_editor_subsystem(u.EditorActorSubsystem).get_selected_level_actors()
            opts = make_options(self.pose_mode, assets)
            title = "Pose to Motion" if self.pose_mode else "Multi Motion Inbetweener"
            view = u.EditorDialogLibraryObjectDetailsViewOptions()
            view.show_object_name = False
            view.allow_resizing, view.min_width, view.min_height = True, 760, 600
            while u.EditorDialog.show_object_details_view(title, opts, view):
                try:
                    generate(opts)
                    break
                except ValueError as exc:
                    u.EditorDialog.show_message(title, str(exc), u.AppMsgType.OK)
        except Exception as exc:
            u.EditorDialog.show_message("Motion Inbetweener", str(exc), u.AppMsgType.OK)


def add_entries(menu_name, menu, entries):
    for poses, name, title, hint in (
            (False, "MultiInbetween", "Multi Motion Inbetweener…", "Keep selected clip ranges and generate the transitions between them."),
            (True, "PoseToMotion", "Pose to Motion…", "Generate motion from ordered static key poses at 30 fps.")):
        entry = CubelessComposeMenu()
        entry.pose_mode = poses
        entry.init_entry("CubelessMotionInbetweener", menu_name, "Animation", name, title, hint)
        menu.add_menu_entry_object(entry)
        entries.append(entry)
