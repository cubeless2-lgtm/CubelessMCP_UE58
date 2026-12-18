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


def edge_locks(poses, samples, side, scale, fps, floor, edge, neighbor, count, locks):
    """Extend a planted source foot into a short, reachable part of the transition."""
    fade = max(2, round(.13*fps))
    step = 1 if edge == 0 else -1
    anchor, height = samples[edge]
    if (height > floor+2.5*scale or neighbor[1] > floor+2.5*scale or
            anchor.distance2d(neighbor[0])*fps > 40.*scale):
        return
    # Never pull an airborne or fully extended leg down to meet the floor.
    span = 0
    for k in range(1, min(count//2, round(.24*fps))+1):
        i = edge + k*step
        point, low = samples[i]
        if (low > floor+3.*scale or point.distance2d(anchor) > 33.*scale or
                point.distance2d(samples[i-step][0])*fps > 185.*scale):
            break
        hip, knee, foot = [_bone(poses[i], b+side).translation for b in ("thigh", "calf", "foot")]
        offset = anchor-point
        offset.z = floor+.18*scale-low
        reach = (hip-knee).length() + (knee-foot).length()
        if (foot+offset-hip).length() > reach-.15*scale:
            break
        span = k
    if not span:
        return
    limit = max(3.*scale, anchor.distance2d(samples[edge+span*step][0]))
    for k in range(1, min(count, span+fade)):
        i = edge+k*step
        weight = _ease(1.-max(0, k-span)/fade)
        if k > span:
            # The correction must diminish as the foot swings away, even when
            # its distance to the anchor grows faster than the blend decays.
            weight *= min(1., limit/max(.001, anchor.distance2d(samples[i][0])))
            weight *= _ease((floor+6.*scale-samples[i][1])/(3.*scale))
        if weight <= 0.:
            continue
        if i in locks:
            other, w = locks[i]
            # A short gap may be influenced by both ends. Crossfade the targets.
            anchor_mix = (other*w + anchor*weight)/(w+weight)
            locks[i] = anchor_mix, min(1., w+weight)
        else:
            locks[i] = anchor, weight


def correct(pose, side, samples, scale, fps, index, floor, lock=None):
    # Slow, low forefoot samples form a support run. Moving feet need clearance instead.
    def speed(i):
        a, b = max(0, i-1), min(len(samples)-1, i+1)
        return samples[a][0].distance2d(samples[b][0])*fps/(b-a)/scale
    def support(i, extending=False):
        # A landing can be preceded by a fast swing. Include the first still sample
        # and the last one before takeoff without pinning a passing foot.
        nearby = samples[i][0]
        slow = min((nearby.distance2d(samples[j][0]) for j in (i-1, i+1)
                    if 0 <= j < len(samples)), default=float("inf"))*fps/scale
        return samples[i][1] < floor+2.5*scale and (speed(i) < (85. if extending else 55.) or slow < 30.)
    pt, low = samples[index]
    edge = min(index, len(samples)-1-index)*30./fps
    motion = speed(index)
    delta = u.Vector()
    # Allow a slow, short stance to continue through toe roll. A fast passing foot
    # cannot initiate a stance by itself, even when it is close to the floor.
    if not lock and support(index, True) and motion <= 85.:
        radius = max(3, round(.14*fps))
        start = end = index
        while start and index-start <= radius and support(start-1, True):
            start -= 1
        while end+1 < len(samples) and end-index <= radius and support(end+1, True):
            end += 1
        if (start > 0 and end < len(samples)-1 and max(2, round(fps/15)) <= end-start <= radius
                and any(support(i) for i in range(start, end+1))):
            anchor = (samples[start][0]+samples[end][0])*.5
            if all(anchor.distance2d(samples[i][0]) < 3.*scale for i in range(start, end+1)):
                lock = anchor, 1.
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
    if lock:
        anchor, weight = lock
        planted = anchor-pt
        planted.z = max(-3.*scale, min(10.*scale, floor+.18*scale-low))
        delta = delta*(1.-weight) + planted*weight
    if delta.length() > 0.001:
        _leg(pose, side, delta)
