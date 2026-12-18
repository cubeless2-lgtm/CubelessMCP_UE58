"""Compose UE animation samples on the game thread. Worker inputs are plain numbers."""
from pathlib import Path
import time
import unreal as u
import cubeless_inbetween_bake as bake
import cubeless_motion_contact as contact

LOCAL = bake.LOCAL
MODEL_BONES = set(bake.MAPPING.values())
LIB = u.AnimationLibrary


def _validate_sequence(clip, index):
    if not isinstance(clip, u.AnimSequence):
        raise ValueError(f"Row {index}: select an Animation Sequence.")
    if clip.get_editor_property("additive_anim_type") != u.AdditiveAnimationType.AAT_NONE:
        raise ValueError(f"Row {index}: bake the additive animation to an absolute sequence first.")
    return clip.data_model_interface


def _plan(sk, source, suffix, fps):
    if not sk:
        raise ValueError("Missing skeleton.")
    reference = sk.get_reference_pose()
    # UE FNames compare case-insensitively. Imported corrective tracks often differ in case.
    names = [str(b).lower() for b in reference.get_bone_names()]
    missing = (MODEL_BONES | {"root"}) - set(names)
    if missing or names[0] != "root":
        raise ValueError("Requires UE5 Manny/Quinn FK bones and root. Missing: " + ", ".join(sorted(missing)))
    folder, name = "/Game/GeneratedMotion", "AS"
    if source:
        path = source.get_path_name()
        if path.startswith("/Game/"):
            folder = path.rsplit("/", 1)[0]
        name = source.get_name()
    return dict(skeleton=sk, reference=bake.snapshot(reference, bake.MAPPING), names=names,
                folder=folder, name=name+suffix, fps=fps, count=0, jobs=[], markers=[],
                root_motion=False, bones=MODEL_BONES | {"root"}, sections=[])


def _snapshot(pose):
    return bake.snapshot(pose, bake.MAPPING)


def _job(plan, frames, poses, label):
    samples = round((frames[-1]-frames[0])*30/plan["fps"]) + 1
    if not 12 <= samples <= 1200:
        raise ValueError(f"{label}: use 12 to 1200 samples at 30 fps, including context.")
    ids = [round((f-frames[0])*(samples-1)/(frames[-1]-frames[0])) for f in frames]
    if any(a >= b for a, b in zip(ids, ids[1:])):
        raise ValueError(f"{label}: leave at least one model frame between keys.")
    plan["jobs"].append(dict(samples=samples, frames=frames, margin=0,
                             anchors=[(i, _snapshot(p)) for i, p in zip(ids, poses)]))


def _static_pose(row, index):
    asset, actor, frame = row.source, row.actor, row.source_frame
    if bool(asset) == bool(actor):
        raise ValueError(f"Pose {index}: choose one animation source OR one posed level actor.")
    if actor:
        component = actor.skeletal_mesh_component
        mesh = component.get_skeletal_mesh_asset()
        if not mesh or not component.get_num_bones():
            raise ValueError(f"Pose {index}: select a live actor with a skeletal mesh.")
        sk = mesh.get_editor_property("skeleton")
        pose = sk.get_reference_pose()
        bones = set()
        for bone in map(str, pose.get_bone_names()):
            if component.get_bone_index(bone) >= 0:
                bones.add(bone.lower())
                t = component.get_bone_transform(bone, u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
                pose.set_bone_pose(t, bone, LOCAL)
        if (MODEL_BONES | {"root"}) - bones:
            raise ValueError(f"Pose {index}: the actor needs a complete Manny/Quinn rig.")
    else:
        clip = asset
        if isinstance(asset, u.PoseAsset):
            clip = asset.get_editor_property("source_animation")
            names = list(map(str, asset.get_pose_names()))
            if not clip or asset.get_editor_property("additive_pose") or clip.get_skeleton() != asset.get_skeleton():
                raise ValueError(f"Pose {index}: use a non-additive Pose Asset with its matching source sequence.")
            if len(names) != clip.data_model_interface.get_number_of_keys():
                raise ValueError(f"Pose {index}: pose count and source frames differ. Select the sequence directly.")
            if row.pose_name.strip():
                if row.pose_name.strip() not in names:
                    raise ValueError(f"Pose {index}: unknown pose name. Available: {', '.join(names[:12])}")
                frame = names.index(row.pose_name.strip())
        elif row.pose_name.strip():
            raise ValueError(f"Pose {index}: Pose Name applies only to a Pose Asset.")
        model = _validate_sequence(clip, index)
        if not 0 <= frame < model.get_number_of_keys():
            raise ValueError(f"Pose {index}: frame must be in 0..{model.get_number_of_keys()-1}.")
        sk = clip.get_skeleton()
        bones = {str(b).lower() for b in model.get_bone_track_names()}
        pose = bake.raw_pose(clip, frame)
    if "root" not in {str(b).lower() for b in pose.get_bone_names()}:
        raise ValueError(f"Pose {index}: requires a root bone named root.")
    root = pose.get_bone_pose("root", LOCAL)
    root.translation = row.root_position_cm
    pose.set_bone_pose(root, "root", LOCAL)
    return sk, bones, pose


def pose_plan(rows):
    if len(rows) < 2:
        raise ValueError("Add at least two poses.")
    plan, time = None, 0
    for i, row in enumerate(rows, 1):
        sk, bones, pose = _static_pose(row, i)
        if plan is None:
            plan = _plan(sk, row.source, "_PoseMotion", 30)
        if sk != plan["skeleton"]:
            raise ValueError(f"Pose {i}: retarget all poses to the same skeleton.")
        plan["bones"].update(bones)
        plan["sections"].append(dict(start=time, end=time, pose=pose))
        if i < len(rows):
            if row.frames_to_next < 0:
                raise ValueError("Frames to next pose must be positive or zero for the default.")
            time += row.frames_to_next or 30
    plan["count"] = time+1
    # Use a shared velocity at a key. Stop at reversals rather than overshooting a waypoint.
    sections = plan["sections"]
    rates = [(b.root_position_cm-a.root_position_cm)/(a.frames_to_next or 30)
             for a, b in zip(rows, rows[1:])]
    def slope(a, b):
        return 2*a*b/(a+b) if a*b > 0. else 0.
    velocities = [rates[0]]
    for a, b in zip(rates, rates[1:]):
        velocities.append(u.Vector(slope(a.x,b.x), slope(a.y,b.y), 0.))
    velocities.append(rates[-1])
    for i, section in enumerate(sections[:-1]):
        span = sections[i+1]["start"]-section["end"]
        section["tangents"] = velocities[i]*span, velocities[i+1]*span
    _job(plan, [s["start"] for s in plan["sections"]], [s["pose"] for s in plan["sections"]], "Pose timeline")
    return plan


def _clip_pose(section, frame):
    pose = bake.raw_pose(section["clip"], section["first"] + frame-section["start"])
    alignment = section["alignment"]
    if alignment is not None:
        root = pose.get_bone_pose("root", LOCAL)
        pose.set_bone_pose(root * alignment, "root", LOCAL)
    return pose


def _align(previous, section, gap):
    # Match root heading and extrapolate horizontal travel from the two boundary velocities.
    last = previous["end"]
    first = section["start"]
    def root(s, i):
        return _clip_pose(s, i).get_bone_pose("root", LOCAL)
    a, b = root(previous, last), root(section, first)
    yaw = a.rotation.rotator().yaw - b.rotation.rotator().yaw
    align = u.Transform(rotation=u.Rotator(yaw=yaw))
    incoming = a.translation - root(previous, last-1).translation
    outgoing = (root(section, first+1).translation-b.translation)
    travel = (incoming + align.rotation.rotate_vector(outgoing)) * (gap*0.5)
    travel.z = 0
    align.translation = a.translation + travel - (b * align).translation
    section["alignment"] = align
    previous["tangents"] = (incoming*gap, align.rotation.rotate_vector(outgoing)*gap)


def _bridge(plan, left, right):
    # Two extra source samples on both sides constrain velocity. Do not duplicate endpoints.
    stride = max(1, round(plan["fps"]/30))
    a, b = left["end"], right["start"]
    l = min(2, (a-left["start"])//stride)
    r = min(2, (right["end"]-b)//stride)
    before = [a-i*stride for i in range(l, -1, -1)]
    after = [b+i*stride for i in range(r+1)]
    poses = [_clip_pose(left, i) for i in before] + [_clip_pose(right, i) for i in after]
    _job(plan, before+after, poses, f'Transition {len(plan["jobs"])+1}')


def clip_plan(rows, allow_bone_only):
    if len(rows) < 2:
        raise ValueError("Add at least two clips.")
    plan, previous, gap = None, None, 0
    for i, row in enumerate(rows, 1):
        clip = row.sequence
        model = _validate_sequence(clip, i)
        rate = model.get_frame_rate()
        fps = rate.numerator/rate.denominator
        if fps not in (30, 60):
            raise ValueError(f"Clip {i}: use a 30 or 60 fps sequence.")
        if plan is None:
            plan = _plan(clip.get_skeleton(), clip, "_MultiMotion", int(fps))
        if clip.get_skeleton() != plan["skeleton"] or fps != plan["fps"]:
            raise ValueError(f"Clip {i}: all clips need the same skeleton and sample rate.")
        first, last = row.start_frame, row.end_frame or model.get_number_of_keys()-1
        if not 0 <= first < last < model.get_number_of_keys():
            raise ValueError(f"Clip {i}: choose two or more frames within 0..{model.get_number_of_keys()-1}.")
        if not allow_bone_only and (LIB.get_animation_notify_events(clip) or
                                    model.get_number_of_float_curves() or model.get_number_of_transform_curves()):
            raise ValueError(f"Clip {i} has notifies or curves. Enable omission only if a bone animation is sufficient.")
        start = previous["end"] + gap if previous else 0
        end = start + last-first
        if end > 6000:
            raise ValueError("Split the timeline into shorter takes (maximum 6000 frame intervals).")
        # Preserve the original while the user edits it during inference. Slots are reused across jobs.
        work = u.SystemLibrary.duplicate_object(clip, u.find_package("/Engine/Transient"),
                                               f"{bake._WORK_NAME}_Clip_{i}")
        if not work:
            raise RuntimeError(f"Could not snapshot clip {i}.")
        section = dict(start=start, end=end, clip=work, first=first, alignment=None)
        plan["bones"].update(str(b).lower() for b in model.get_bone_track_names())
        plan["root_motion"] |= clip.get_editor_property("enable_root_motion")
        for track in LIB.get_animation_notify_track_names(clip):
            for marker in LIB.get_animation_sync_markers_for_track(clip, track):
                t = marker.get_editor_property("time")
                if first/fps-1e-6 <= t <= last/fps+1e-6:
                    plan["markers"].append((str(track), str(marker.get_editor_property("marker_name")),
                                            max(start/fps, min(end/fps, t+(start-first)/fps))))
        if previous:
            _align(previous, section, gap)
            _bridge(plan, previous, section)
        plan["sections"].append(section)
        previous = section
        gap = row.transition_frames or int(fps//2)
        if i < len(rows) and gap < 2:
            raise ValueError("Each transition needs at least one interior frame.")
    plan["count"] = previous["end"] + 1
    return plan


def _between(left, right, alpha, bones):
    # Build an absolute carrier pose even when the two sources have different track sets.
    pose = left.copy()
    for bone in bones:
        a, b = left.get_bone_pose(bone, LOCAL), right.get_bone_pose(bone, LOCAL)
        a.translation = a.translation*(1-alpha) + b.translation*alpha
        a.scale3d = a.scale3d*(1-alpha) + b.scale3d*alpha
        a.rotation = a.rotation.slerp_quat(b.rotation, alpha)
        pose.set_bone_pose(a, bone, LOCAL)
    return pose


def _store_markers(out, plan):
    tracks = set(map(str, LIB.get_animation_notify_track_names(out)))
    for track, name, time in plan["markers"]:
        if track not in tracks:
            LIB.add_animation_notify_track(out, track)
            tracks.add(track)
        LIB.add_animation_sync_marker(out, name, time, track)
    if len(LIB.get_animation_sync_markers(out)) != len(plan["markers"]):
        raise RuntimeError("Sync marker write failed.")


def _publish(plan, keys, folder):
    tools = u.AssetToolsHelpers.get_asset_tools()
    package, name = tools.create_unique_asset_name(folder+"/"+plan["name"], "")
    disk = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir()))/(package[6:]+".uasset")
    if not package.startswith("/Game/") or disk.exists():
        raise RuntimeError(f"Cannot reserve a new output: {package}")
    factory = u.AnimSequenceFactory()
    factory.target_skeleton = plan["skeleton"]
    factory.preview_skeletal_mesh = LIB.get_skeleton_preview_mesh(plan["skeleton"])
    out = tools.create_asset(name, folder, u.AnimSequence, factory)
    if not out:
        raise RuntimeError(f"Could not create {package}.")
    def owned():
        return (u.SystemLibrary.is_valid(out) and out.get_path_name() == package+"."+name
                and not disk.exists())

    def check_owner():
        if not owned():
            raise RuntimeError(f"The pending output was moved, saved or removed: {package}")
    try:
        yield "Creating asset", 60
        check_owner()
        ctrl = out.controller
        ctrl.open_bracket("Write motion sequence", False)
        try:
            ctrl.set_frame_rate(u.FrameRate(numerator=plan["fps"], denominator=1), False)
            ctrl.set_number_of_frames(u.FrameNumber(plan["count"]-1), False)
            model = out.data_model_interface
            rate = model.get_frame_rate()
            if model.get_number_of_keys() != plan["count"] or rate.numerator/rate.denominator != plan["fps"]:
                raise RuntimeError("The new animation has a different sample count or rate.")
            for index, (bone, values) in enumerate(keys.items(), 1):
                check_owner()
                if not ctrl.add_bone_curve(bone, False):
                    raise RuntimeError(f"Cannot create {bone} track.")
                bake._set_track(ctrl, bone, values)
                yield "Writing tracks", 60+20*index//len(keys)
        finally:
            ctrl.close_bracket(False)
        check_owner()
        if out.get_editor_property("enable_root_motion") != plan["root_motion"]:
            out.set_editor_property("enable_root_motion", plan["root_motion"])
        _store_markers(out, plan)
        # GetAnimPoseAtFrame can synchronously finish outstanding compression even for
        # raw poses. UE 5.8 does not expose the sequence compilation fence to Python.
        # Give it a bounded head start across Slate ticks, without sleeping the game thread.
        # Include scheduling overhead for a throttled background editor.
        until = time.monotonic() + min(2., 1. + plan["count"]*len(keys)*.00004)
        yield "Finalizing tracks", 80
        while time.monotonic() < until:
            check_owner()
            yield "Finalizing tracks", 80
        for i in range(plan["count"]):
            check_owner()
            observed = bake.raw_pose(out, i)
            for index, (bone, values) in enumerate(keys.items(), 1):
                if not bake._close(observed.get_bone_pose(bone, LOCAL), values[i]):
                    raise RuntimeError(f"Readback mismatch at {bone}, frame {i}.")
                if index % 48 == 0:
                    yield "Verifying", 80+18*i//plan["count"]
            yield "Verifying", 80+18*(i+1)//plan["count"]
        yield "Saving", 99
        check_owner()
        if not u.EditorAssetLibrary.save_loaded_asset(out, False):
            raise RuntimeError(f"Save failed for {package}.")
    except (Exception, GeneratorExit) as exc:
        if not owned():
            raise RuntimeError(f"Output ownership changed. No cleanup attempted: {package}") from exc
        if not u.EditorAssetLibrary.delete_loaded_asset(out):
            raise RuntimeError(f"Could not clean up the failed output at {package}") from exc
        raise
    return out


def _transition(plan, section, left, right, job, rotations, hips, bones, ordered, helpers, probes,
                neighbors=()):
    start = section["end"]
    end = next(f for f in job["frames"] if f > start)
    first, final = contact.helper_offsets(left, helpers), contact.helper_offsets(right, helpers)
    samples = {s: [contact.sample(left, s, v)] for s, v in probes.items()}
    fps = plan["fps"]
    count = end-start
    # Keep only a short look-ahead of full UE poses. Support detection reads lightweight samples.
    pending = {}
    locks = {s: {} for s in probes}
    ahead = min(fps+1, count-1) if probes else 0
    for i in range(1, count+ahead):
        if i <= count:
            t = i/count
            if i == count:
                pose = right
            else:
                pose = _between(left, right, t, bones)
                if "tangents" in section:
                    contact.root_curve(pose, left, right, section["tangents"], t)
                bake._sample_pose(pose, start+i, job, ordered, (), rotations, hips)
                pending[i] = pose
            for s, v in probes.items():
                samples[s].append(contact.sample(pose, s, v))
            if neighbors and i in (ahead, count):
                # The rolling pose buffer contains the leading and trailing windows
                # at these two points, even on transitions longer than one second.
                edge, neighbor = (0, neighbors[0]) if i == ahead else (count, neighbors[1])
                for s, v in probes.items():
                    contact.edge_locks(pending, samples[s], s, v[0], fps, section["floor"],
                                       edge, contact.sample(neighbor, s, v), count, locks[s])
        j = i-ahead
        if 0 < j < count:
            pose = pending.pop(j)
            for s, v in probes.items():
                contact.correct(pose, s, samples[s], v[0], fps, j, section["floor"], locks[s].get(j))
            contact.place_helpers(pose, first, final, j/count)
            yield pose
        else:
            yield None


def compose(plan, results, folder, foot_lock=True):
    # All unmodified ranges and anchor frames are read from the original snapshots.
    bones = [b for b in plan["names"] if b in plan["bones"] and not b.startswith("vb ")]
    missing = plan["bones"] - set(bones)
    if missing:
        raise ValueError("Cannot write unsupported tracks: " + ", ".join(sorted(missing)))
    ordered = [b for b in bones if b in MODEL_BONES]
    helpers = [b for b in bones if b in bake.IK_DRIVERS]
    probes = {}
    if foot_lock:
        ref = plan["skeleton"].get_reference_pose()
        probes = {s: contact.sole_probes(ref, s) for s in ("_l", "_r")}
    keys = {b: [] for b in bones}
    def append(pose):
        for b in bones:
            keys[b].append(pose.get_bone_pose(b, LOCAL))
    sections = plan["sections"]
    static = "pose" in sections[0]
    for n, section in enumerate(sections):
        if static:
            last = section["pose"]
            append(last)
        else:
            for frame in range(section["start"], section["end"]+1):
                last = _clip_pose(section, frame)
                append(last)
                yield "Assembling", 20+40*(frame+1)//plan["count"]
        if n+1 == len(sections):
            break
        following = sections[n+1]
        right = following["pose"] if static else _clip_pose(following, following["start"])
        if not static or n == 0:
            index = 0 if static else n
            job = plan["jobs"][index]
            rotations, hips = yield from bake.decode_steps(results[index], job["samples"])
        section["floor"] = min(p.get_bone_pose("root", LOCAL).translation.z for p in (last, right))
        neighbors = () if static or not probes else (
            _clip_pose(section, section["end"]-1), _clip_pose(following, following["start"]+1))
        for pose in _transition(plan, section, last, right, job, rotations, hips,
                                bones, ordered, helpers, probes, neighbors):
            if pose is not None:
                append(pose)
            yield "Solving contacts", 20+40*len(keys["root"])//plan["count"]
    if any(len(track) != plan["count"] for track in keys.values()):
        raise RuntimeError("Timeline assembly lost or duplicated a frame.")
    return (yield from _publish(plan, keys, folder))
