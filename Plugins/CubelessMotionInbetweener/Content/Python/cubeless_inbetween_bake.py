"""UE game-thread adaptation and baking of the worker's Y-up, metre-based FK."""
import math
import uuid
import unreal as u

WORLD = u.AnimPoseSpaces.WORLD
LOCAL = u.AnimPoseSpaces.LOCAL
MAPPING = {"Hips": "pelvis", "Chest": "spine_01", "Chest2": "spine_02",
           "Chest3": "spine_03", "Chest4": "spine_05", "Neck": "neck_01", "Head": "head"}
for side, suffix in (("Left", "_l"), ("Right", "_r")):
    for joint, bone in (("Collar", "clavicle"), ("Shoulder", "upperarm"), ("Elbow", "lowerarm"),
                        ("Wrist", "hand"), ("Hip", "thigh"), ("Knee", "calf"),
                        ("Ankle", "foot"), ("Toe", "ball")):
        MAPPING[side + joint] = bone + suffix

IK_DRIVERS = {"ik_foot_l": "foot_l", "ik_foot_r": "foot_r",
              "ik_hand_gun": "hand_r", "ik_hand_r": "hand_r", "ik_hand_l": "hand_l"}
# DuplicateObject inherits RF_Standalone from assets in the editor. Reuse a
# private slot per sequence class so successive jobs cannot accumulate snapshots.
_WORK_NAME = "Inbetween_" + uuid.uuid4().hex


def raw_pose(clip, index):
    options = u.AnimPoseEvaluationOptions()
    options.should_retarget = False
    return u.AnimPoseExtensions.get_anim_pose_at_frame(clip, index, options)


def rotation_matrix(q):
    axes = [q.get_axis_x(), q.get_axis_y(), q.get_axis_z()]
    return [[getattr(axis, coord) for axis in axes] for coord in ("x", "y", "z")]


def snapshot(pose, mapping):
    positions, rotations = {}, {}
    for bone in mapping.values():
        transform = pose.get_bone_pose(bone, WORLD)
        v, q = transform.translation, transform.rotation
        positions[bone] = [-v.y / 100, v.z / 100, v.x / 100]
        rotations[bone] = rotation_matrix(u.Quat(q.y, -q.z, -q.x, q.w))
    return positions, rotations


def prepare(clip, start, end, pins, margin):
    if not isinstance(clip, u.AnimSequence):
        raise ValueError("Select an Animation Sequence.")
    if clip.get_editor_property("additive_anim_type") != u.AdditiveAnimationType.AAT_NONE:
        raise ValueError("Select an absolute animation. Additive clips need an explicit base pose.")
    model = clip.data_model_interface
    keys = model.get_number_of_keys()
    rate = model.get_frame_rate()
    fps = rate.numerator / rate.denominator
    if not 0 <= start < end < keys or end - start < 2:
        raise ValueError(f"Choose a range with at least one interior frame inside 0..{keys - 1}.")
    if margin < 0 or any(not start < i < end for i in pins) or len(set(pins)) != len(pins):
        raise ValueError("Anchor frames must be distinct and strictly inside the range.")
    samples = round((end-start)*30/fps) + 1
    anchor_frames = sorted([start, *pins, end])
    sample_ids = [round((i-start)*(samples-1)/(end-start)) for i in anchor_frames]
    if not 12 <= samples <= 1200 or len(set(sample_ids)) != len(sample_ids):
        raise ValueError("Select 12..1200 samples at 30 fps and space anchor frames apart.")
    reference = clip.get_editor_property("skeleton").get_reference_pose()
    names = set(map(str, reference.get_bone_names()))
    missing = set(MAPPING.values()) - names
    if missing:
        raise ValueError("Requires UE5 Manny/Quinn FK hierarchy. Missing: " + ", ".join(sorted(missing)))
    anchors = [(sample, snapshot(raw_pose(clip, frame), MAPPING))
               for frame, sample in zip(anchor_frames, sample_ids)]
    return dict(keys=keys, fps=fps, samples=samples, frames=anchor_frames, margin=margin,
                reference=snapshot(reference, MAPPING), anchors=anchors)


def from_matrix(matrix):
    if not all(math.isfinite(v) for row in matrix for v in row):
        raise ValueError("Non-finite worker rotation")
    x, y = (u.Vector(*(row[i] for row in matrix)) for i in (0, 1))
    q = u.MathLibrary.make_rot_from_xy(x, y).quaternion()
    return u.Quat(-q.z, q.x, -q.y, q.w)


def from_position(xyz):
    if not all(math.isfinite(v) for v in xyz):
        raise ValueError("Non-finite worker position")
    return u.Vector(xyz[2]*100, -xyz[0]*100, xyz[1]*100)


def decode_steps(data, count):
    hips = data["hips_ctrl"]
    tracks = {}
    for item in [hips, *data["fk_rotations"]]:
        matrices = item["rot"]
        values = []
        for i in range(0, len(matrices), 32):
            values.extend(from_matrix(m) for m in matrices[i:i+32])
            yield
        tracks[item["bone"]] = values
    positions = [from_position(p) for p in hips["pos_m"]]
    if hips["bone"] != MAPPING["Hips"] or set(tracks) != set(MAPPING.values()):
        raise ValueError("Worker returned an incomplete or mismatched rig mapping.")
    if len(positions) != count or any(len(t) != count for t in tracks.values()):
        raise ValueError("Worker returned incomplete tracks.")
    return tracks, positions


def _close(a, b):
    return ((a.translation-b.translation).length() < 0.015 and
            (a.scale3d-b.scale3d).length() < 0.0001 and
            a.rotation.angular_distance(b.rotation) < 0.003)


def _sample_pose(pose, frame, job, ordered, helpers, rotations, hips):
    start, *_, end = job["frames"]
    pos = (frame-start)*(job["samples"]-1)/(end-start)
    lo = math.floor(pos)
    hi = min(lo+1, job["samples"]-1)
    alpha = pos-lo
    weight = min(1., min(abs(frame-f) for f in job["frames"])/max(1,job["margin"]))
    weight = weight*weight*(3-2*weight)
    # set_bone_pose regenerates every descendant in world space. Keep the original
    # rotations for blending, but keep the FK translations inherited from new parents.
    original = {b: pose.get_bone_pose(b, WORLD).rotation for b in ordered}
    offsets = {b: pose.get_bone_pose(b, WORLD).make_relative(pose.get_bone_pose(IK_DRIVERS[b], WORLD))
               for b in helpers}
    for bone in ordered:
        t = pose.get_bone_pose(bone, WORLD)
        r = rotations[bone]
        t.rotation = original[bone].slerp_quat(r[lo].slerp_quat(r[hi], alpha), weight)
        if bone == "pelvis":
            t.translation += ((hips[lo]*(1-alpha)+hips[hi]*alpha)-t.translation)*weight
        pose.set_bone_pose(t, bone, WORLD)
    for bone in helpers:
        pose.set_bone_pose(offsets[bone] * pose.get_bone_pose(IK_DRIVERS[bone], WORLD), bone, WORLD)


_COMPONENTS = tuple(group+"."+axis for group in ("Location", "Rotation", "Scale") for axis in "XYZ")
_TICK = u.MovieSceneTimeUnit.TICK_RESOLUTION


def _components(t):
    return (*t.translation.to_tuple(), *t.rotation.euler().to_tuple(), *t.scale3d.to_tuple())


def _channels(work, bones, count):
    if not u.SystemLibrary.get_console_variable_int_value("a.AnimSequencer.DirectControlRigMode"):
        return {}
    section = next((s for s in u.ObjectIterator(u.MovieSceneControlRigParameterSection)
                    if s.get_typed_outer(u.AnimSequence) == work), None)
    if not section:
        return {}
    by_name = {str(ch.channel_name): ch for ch in section.get_all_channels()}
    result = {}
    for bone in bones:
        group = [by_name.get(bone+"_CONTROL."+suffix) for suffix in _COMPONENTS]
        for ch in group:
            if not isinstance(ch, u.MovieSceneScriptingFloatChannel):
                return {}
            n = ch.get_num_keys()
            if n not in (0, 1, count):
                return {}
            if n == count:
                a, b = ch.get_keys_by_index([0, count-1])
                if a.get_time(_TICK).frame_number.value != 0 or b.get_time(_TICK).frame_number.value != count-1:
                    return {}
        result[bone] = group
    return result


def _set_track(controller, bone, values):
    if not controller.set_bone_track_keys(bone, [v.translation for v in values],
                                          [v.rotation for v in values], [v.scale3d for v in values], False):
        raise RuntimeError(f"Could not write {bone}")


def _constant_value(channel, fallback):
    if channel.get_num_keys() == 1:
        return channel.get_keys_by_index([0])[0].get_value()
    return channel.get_default() if channel.has_default() else fallback


def _patch_dense(work, job, keys, channels):
    # One real track goes through the animation controller to invalidate the model
    # GUID and compressed animation after changing the remaining FK channels.
    count = job["keys"]
    start, *_, end = job["frames"]
    carrier = min(channels, key=lambda b: sum(c.get_num_keys() for c in channels[b]))
    for bone, group in channels.items():
        if bone == carrier:
            continue
        rows = []
        for t in keys[bone]:
            rows.append(_components(t))
            yield
        for axis, c in enumerate(group):
            constant = c.get_num_keys() <= 1
            original = _constant_value(c, rows[0][axis]) if constant else None
            if constant and all(abs(row[axis]-original) < 1e-6 for row in rows):
                continue
            for i, row in enumerate(rows, start):
                if i in job["frames"] and not constant:
                    continue
                # Keep authored Euler values at the guards, including equivalent
                # rotations represented on a different winding.
                value = original if i in job["frames"] else row[axis]
                c.add_key(u.FrameNumber(i), value, time_unit=_TICK,
                          interpolation=u.MovieSceneKeyInterpolation.LINEAR)
                yield
    first = raw_pose(work, 0).get_bone_pose(carrier, LOCAL)
    group = channels[carrier]
    dense = [c.get_num_keys() == count for c in group]
    defaults = [_constant_value(c, fallback) for c, fallback in zip(group, _components(first))]
    values = [first] * count
    if any(dense):
        for left in range(0, count, 128):
            right = min(count, left+128)
            indices = list(range(left, right))
            columns = [[k.get_value() for k in c.get_keys_by_index(indices)] if varies
                       else [default] * len(indices) for c, varies, default in zip(group, dense, defaults)]
            for index, row in zip(indices, zip(*columns)):
                values[index] = u.Transform(location=u.Vector(*row[:3]),
                    rotation=u.Rotator(roll=row[3], pitch=row[4], yaw=row[5]),
                    scale=u.Vector(*row[6:]))
            yield
    values[start:end+1] = keys[carrier]
    _set_track(work.controller, carrier, values)
    yield


def _patch_other_model(work, job, keys):
    # Sparse/cubic curves and older data models do not expose a safe Python range
    # setter. Retain their sampled poses, yielding after each frame and track.
    start, *_, end = job["frames"]
    full = {b: [] for b in keys}
    for i in range(job["keys"]):
        if start <= i <= end:
            for b in keys:
                full[b].append(keys[b][i-start])
        else:
            pose = raw_pose(work, i)
            for b in keys:
                full[b].append(pose.get_bone_pose(b, LOCAL))
        yield
    for b, values in full.items():
        _set_track(work.controller, b, values)
        yield


def bake_steps(clip, job, data, output_folder):
    frames = job["frames"]
    start, end = frames[0], frames[-1]
    folder = output_folder.rstrip("/") if output_folder else clip.get_path_name().rsplit("/",1)[0]
    if not folder.startswith("/Game/") and folder != "/Game":
        raise ValueError("Choose a /Game content folder for the result.")
    if prepare(clip, start, end, frames[1:-1], job["margin"]) != job:
        raise RuntimeError("The source pose, frame rate or range changed. Generate again.")
    # Private snapshot isolates a multi-tick job from edits and AssetTools/SCC autosave.
    work = u.SystemLibrary.duplicate_object(clip, u.find_package("/Engine/Transient"),
                                            _WORK_NAME+"_"+clip.get_class().get_name())
    if not work:
        raise RuntimeError("Could not create an in-memory animation snapshot.")
    rotations, hips = yield from decode_steps(data, job["samples"])
    tracks = set(map(str, work.data_model_interface.get_bone_track_names()))
    path_length = lambda b: len(u.AnimationLibrary.find_bone_path_to_root(work, b))
    ordered = sorted(rotations, key=path_length)
    helpers = sorted(tracks.intersection(IK_DRIVERS), key=path_length)
    keys = {b: [] for b in ordered+helpers}
    for i in range(start, end+1):
        pose = raw_pose(work, i)
        if i not in frames:
            _sample_pose(pose, i, job, ordered, helpers, rotations, hips)
        for b in keys:
            keys[b].append(pose.get_bone_pose(b, LOCAL))
        yield

    ctrl = work.controller
    ctrl.open_bracket("Bake inbetween snapshot", False)
    try:
        for b in keys.keys()-tracks:
            if not ctrl.add_bone_curve(b, False):
                raise RuntimeError(f"Could not create track {b}")
            _set_track(ctrl, b, [keys[b][0]])
            yield
        channels = _channels(work, keys, job["keys"])
        if channels:
            yield from _patch_dense(work, job, keys, channels)
        else:
            yield from _patch_other_model(work, job, keys)
    finally:
        ctrl.close_bracket(False)
    for i in range(start, end+1):
        observed = raw_pose(work, i)
        for b, values in keys.items():
            if not _close(observed.get_bone_pose(b, LOCAL), values[i-start]):
                raise RuntimeError(f"Readback mismatch at {b}, frame {i}")
        yield

    tools = u.AssetToolsHelpers.get_asset_tools()
    package, name = tools.create_unique_asset_name(folder+"/"+clip.get_name(), "_Inbetween")
    out = tools.duplicate_asset(name, folder, work)
    if not out:
        raise RuntimeError("Could not publish the verified animation.")
    try:
        u.EditorAssetLibrary.set_metadata_tag(out, "MotionInbetweener.Source", clip.get_path_name())
        if not u.EditorAssetLibrary.save_loaded_asset(out, False):
            raise RuntimeError(f"Could not save {package}")
    except Exception as exc:
        if out.get_path_name().split(".")[0] != package or not u.EditorAssetLibrary.delete_loaded_asset(out):
            raise RuntimeError(f"Could not clean up the failed output at {package}") from exc
        raise
    return out


