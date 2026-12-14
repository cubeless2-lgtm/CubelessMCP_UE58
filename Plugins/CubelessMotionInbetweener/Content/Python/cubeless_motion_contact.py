"""Post-process generated FK frames in Unreal component space (centimetres)."""
import math
import unreal as u
from cubeless_inbetween_bake import WORLD, IK_DRIVERS


def _bone(pose, name):
    return pose.get_bone_pose(name, WORLD)


def helper_offsets(pose, helpers):
    return {h: _bone(pose, h).make_relative(_bone(pose, IK_DRIVERS[h])) for h in helpers}


def place_helpers(pose, old, new, t):
    # Offset is relative to the FK driver, never to an interpolated temporary skeleton.
    for h, left in old.items():
        right = new[h]
        offset = left.copy()
        offset.translation = left.translation*(1-t) + right.translation*t
        offset.rotation = left.rotation.slerp_quat(right.rotation, t)
        offset.scale3d = left.scale3d*(1-t) + right.scale3d*t
        pose.set_bone_pose(offset * _bone(pose, IK_DRIVERS[h]), h, WORLD)


def root_curve(pose, a, b, tangents, t):
    # The controller will convert the predicted hips back to local space afterwards.
    # Keep authored vertical interpolation, and match horizontal endpoint velocities.
    root = _bone(pose, "root")
    p, q = _bone(a, "root").translation, _bone(b, "root").translation
    v, w = tangents
    xyz = p + (q-p)*(t*t*(3-2*t)) + v*(t*(1-t)**2) - w*(t*t*(1-t))
    xyz.z = root.translation.z
    root.translation = xyz
    pose.set_bone_pose(root, "root", WORLD)


def _ease(x):
    t = min(1., max(0., x))
    return t*t*(3.-2.*t)


def sole_probes(reference, side):
    # Approximate heel and forefoot using both bones, including shoe width and toe roll.
    foot, ball = [_bone(reference, b+side) for b in ("foot", "ball")]
    a, b = foot.translation, ball.translation
    along = (b-a).normal2d()
    width = u.Vector(-along.y, along.x, 0.)
    scale = max(0.5, min(2., (b-a).length()/16.8))
    def local(t, x, y):
        p = t.translation + (along*x + width*y)*scale
        p.z = -0.6*scale
        return t.inverse_transform_location(p)
    return (scale, [local(foot, x, y) for x in (-3., 1.) for y in (-3., 3.)],
            [local(ball, x, y) for x in (0., 5.) for y in (-3., 3.)])


def sample(pose, side, probes):
    foot, ball = [_bone(pose, b+side) for b in ("foot", "ball")]
    _, heel, toe = probes
    low = min([foot.transform_location(p).z for p in heel] +
              [ball.transform_location(p).z for p in toe])
    return ball.translation, low


def _turn(pose, name, end, target):
    joint = _bone(pose, name)
    a, b = end-joint.translation, target-joint.translation
    if min(a.length(), b.length()) < 1.e-4:
        return
    joint.rotation = a.normal().find_quat_between_normals(b.normal()) * joint.rotation
    pose.set_bone_pose(joint, name, WORLD)


def _leg(pose, side, move):
    # Analytic two-link IK retains segment lengths, knee plane and the ankle orientation.
    thigh, shin, foot = ("thigh"+side, "calf"+side, "foot"+side)
    a, b = _bone(pose, thigh).translation, _bone(pose, shin).translation
    ankle = _bone(pose, foot)
    c, target = ankle.translation, ankle.translation+move
    l1, l2, span = (b-a).length(), (c-b).length(), (target-a).length()
    if min(l1, l2, span) < 0.01:
        return
    axis = (target-a)/span
    length = min(l1+l2-0.001, max(abs(l1-l2)+0.001, span))
    along = (l1*l1-l2*l2+length*length)/(2.*length)
    # Transport the old bend plane, avoiding knee flips as a leg straightens.
    old = (c-a).normal()
    pole = (b-a) - old*(b-a).dot(old)
    if pole.length() < 0.01:
        pole = _bone(pose, "root").rotation.get_axis_y()
        pole = pole - old*pole.dot(old)
    pole = old.find_quat_between_normals(axis).rotate_vector(pole.normal())
    knee = a + axis*along + pole*math.sqrt(max(0., l1*l1-along*along))
    _turn(pose, thigh, b, knee)
    _turn(pose, shin, _bone(pose, foot).translation, a+axis*length)
    solved = _bone(pose, foot)
    solved.rotation = ankle.rotation
    pose.set_bone_pose(solved, foot, WORLD)


def correct(pose, side, samples, scale, fps, index, floor):
    # Slow, low forefoot samples form a support run. Moving feet need clearance instead.
    def speed(i):
        a, b = max(0, i-1), min(len(samples)-1, i+1)
        return samples[a][0].distance2d(samples[b][0])*fps/(b-a)/scale
    def support(i):
        # A landing can be preceded by a fast swing. Include the first still sample
        # and the last one before takeoff without pinning a passing foot.
        nearby = samples[i][0]
        slow = min((nearby.distance2d(samples[j][0]) for j in (i-1, i+1)
                    if 0 <= j < len(samples)), default=float("inf"))*fps/scale
        return samples[i][1] < floor+2.5*scale and (speed(i) < 55. or slow < 30.)
    pt, low = samples[index]
    edge = min(index, len(samples)-1-index)*30./fps
    motion = speed(index)
    delta = u.Vector()
    if support(index):
        start = index
        while start and index-start < fps and support(start-1):
            start -= 1
        end = index
        while end+1 < len(samples) and end-index < fps and support(end+1):
            end += 1
        if end-start >= max(2, round(fps/15)):
            anchor = start if start == 0 else end if end == len(samples)-1 else (start+end)//2
            offset = samples[anchor][0] - pt
            offset.z = 0.
            delta = offset * min(1., 3.*scale/max(0.001, offset.length())) * _ease((95-motion)/35)
    # Low sliding swings get a soft toe lift. Never lower a foot that is already airborne.
    clearance = scale*(0.18 + 4.5*_ease((motion-48.)/110.)*_ease(edge/3.))
    delta.z = min(10.*scale, max(0., floor+clearance-low))
    if delta.length() > 0.001:
        _leg(pose, side, delta)
