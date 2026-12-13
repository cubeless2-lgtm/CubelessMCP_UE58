"""Line-delimited JSON client for the separately installed v1.0.0 worker."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
import threading


def relative_height_inputs(mapping, reference, anchors, settings):
    # The retargeter grounds every prediction. Express both the poses and reach
    # targets relative to the same support plane so a lifted clip is translation invariant.
    feet = [mapping[j] for j in ("LeftToe", "RightToe", "LeftAnkle", "RightAnkle")]
    floor = min(p[b][1] for _, (p, _) in anchors for b in feet)
    lift = floor - min(reference[0][b][1] for b in feet)
    def relative(v):
        return [v[0], v[1] - lift, v[2]]
    poses = [(i, ({b: relative(v) for b, v in p.items()}, r)) for i, (p, r) in anchors]
    options = dict(settings)
    if "handles" in options:
        options["handles"] = [dict(h, world_pos_m=relative(h["world_pos_m"])) for h in options["handles"]]
    return poses, options


def restore_height(hips, anchors, pelvis):
    offsets = [(i, p[pelvis][1] - hips[i][1]) for i, (p, _) in anchors]
    # Preserve the prediction's local vertical motion between successive pinned heights.
    for (first, a), (last, b) in zip(offsets, offsets[1:]):
        for i in range(first, last):
            hips[i][1] += a + (b - a) * (i - first) / (last - first)
    hips[-1][1] += offsets[-1][1]


def generate(folder, mapping, reference, anchors, settings):
    folder = Path(folder).expanduser().resolve()
    python = folder / "runtime" / "python.exe"
    worker = folder / "inference" / "worker.py"
    model = folder / "model"
    for path in (python, worker, model / "model_meta.json", model / "model.onnx"):
        if not path.is_file():
            raise ValueError(f"Worker installation missing {path}")
    meta = json.loads((model / "model_meta.json").read_text(encoding="utf-8"))
    style = settings["style"]
    if style != "None" and style not in set(meta.get("style_stats", {})) | set(meta.get("style_presets", {})):
        raise ValueError(f"Unknown Motion Feel preset: {style}. Choices: {', '.join(meta.get('style_presets', {}))}")
    count = settings["frames"]
    if not 12 <= count <= 1200:
        raise ValueError("Select a duration of 12 to 1200 model samples at 30 fps.")
    source_anchors = anchors
    anchors, settings = relative_height_inputs(mapping, reference, anchors, settings)
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as errors:
        proc = subprocess.Popen([str(python), "-u", str(worker)], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=errors, text=True, encoding="utf-8",
                                creationflags=subprocess.CREATE_NO_WINDOW)
        timer = threading.Timer(240, proc.kill)
        timer.daemon = True
        timer.start()
        def read_reply():
            line = proc.stdout.readline()
            if not line:
                errors.seek(0)
                raise RuntimeError("Worker exited or timed out. " + errors.read()[-1600:])
            reply = json.loads(line)
            if reply.get("status") not in ("ok", "ready"):
                raise RuntimeError(reply.get("error", str(reply)))
            return reply
        def call(command, **arguments):
            proc.stdin.write(json.dumps(dict(cmd=command, **arguments), allow_nan=False) + "\n")
            proc.stdin.flush()
            return read_reply()
        try:
            read_reply()
            call("calibrate_rig", calib_id="ue", profile={"read_map": mapping},
                 rest_world_pos_m=reference[0], rest_world_rot=reference[1],
                 canon_offsets_m=meta["offsets_m"])
            poses = []
            guide_args = {key: settings[key] for key in ("path_curve", "handles") if key in settings}
            scaled = {}
            for frame, (position, rotation) in anchors:
                reply = call("target_pose_to_canonical", calib_id="ue", posed_world_pos_m=position,
                             posed_world_rot=rotation, canon_offsets_m=meta["offsets_m"], **guide_args)
                for key in guide_args:
                    scaled[key] = reply["scaled_" + key]
                guide_args.clear()
                poses.append((frame, reply["pose"]))
            request = dict(settings, model_dir=str(model), start_pose=poses[0][1], end_pose=poses[-1][1],
                           inbetweens=[{"frame": i + 1, "pose": p} for i, p in poses[1:-1]], return_motion_data=True)
            request.update(scaled)
            result = call("infer", request=request)
            motion = result["motion"]
            if result["frames"] != count or not math.isclose(motion["fps"], 30):
                raise RuntimeError("Unexpected model frame count or sample rate.")
            converted = call("retarget_motion_to_target", calib_id="ue", canon_root_m=motion["root_pos_m"],
                             canon_local_quats_wxyz=motion["local_quats_wxyz"], fps=motion["fps"],
                             apply_target_foot_ik=settings["foot_ik"], locked_frames=[i for i, _ in poses],
                             target_handles=settings.get("handles"),
                             anchor_start_xz_m=[anchors[0][1][0][mapping["Hips"]][axis] for axis in (0, 2)])
            call("shutdown")
            proc.wait(timeout=5)
            if proc.returncode:
                raise RuntimeError(f"Worker exited with code {proc.returncode}")
            data = converted["retarget_data"]
            restore_height(data["hips_ctrl"]["pos_m"], source_anchors, mapping["Hips"])
            return data, result["provider"], result["elapsed_ms"]
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()
            proc.stdout.close()
