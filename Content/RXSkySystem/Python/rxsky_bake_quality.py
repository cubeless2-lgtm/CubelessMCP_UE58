"""Explicit, reversible UE 5.6 quality settings for offline cloud captures.

Importing this module does not touch the editor. Call snapshot before apply and
restore in the caller's finally block; no assets or config files are saved.
"""
import math

import unreal


FACE_SAMPLES = 8
FACE_RESOLUTION = 2048
OUTPUT_RESOLUTION = 1024

# Engine/Source/Runtime/Renderer/Private/VolumetricCloudRendering.cpp:
# primary budget = min(96 * component scale, ViewRaySampleMaxCount), and
# shadow budget = min(10 * component scale, Shadow.ViewRaySampleMaxCount).
# At scale 8 the effective budgets are 768 / 80, despite the shadow cap 128.
# A 0.7 km ray uses about 538 primary samples with DistanceToSampleMaxCount=1.
_CVARS = (
    ("r.VolumetricCloud", "int", 1),
    ("r.VolumetricRenderTarget", "int", 0),
    ("r.VolumetricCloud.DisableCompute", "int", 0),
    ("r.VolumetricCloud.ViewRaySampleMaxCount", "float", 768.0),
    ("r.VolumetricCloud.Shadow.ViewRaySampleMaxCount", "float", 128.0),
    ("r.VolumetricCloud.ReflectionRaySampleMaxCount", "float", 768.0),
    ("r.VolumetricCloud.Shadow.ReflectionRaySampleMaxCount", "float", 128.0),
    ("r.VolumetricCloud.SampleMinCount", "int", 64),
    ("r.VolumetricCloud.SampleClampCount", "int", 768),
    ("r.VolumetricCloud.DistanceToSampleMaxCount", "float", 1.0),
    ("r.VolumetricCloud.StepSizeOnZeroConservativeDensity", "int", 1),
)

# Use current native setters, not the deprecated reflection setters that apply
# a legacy conversion factor. Ordinary SceneCapture2D/Cube use primary settings;
# the reflection fields additionally cover actual reflection/SkyLight captures.
_COMPONENTS = (
    ("view_sample_count_scale", "set_view_sample_count_scale", 8.0),
    ("shadow_view_sample_count_scale", "set_shadow_view_sample_count_scale", 8.0),
    ("reflection_view_sample_count_scale_value", "set_reflection_view_sample_count_scale", 8.0),
    ("shadow_reflection_view_sample_count_scale_value", "set_shadow_reflection_view_sample_count_scale", 8.0),
)

# SceneCaptureRendering.cpp forces PostProcessing off for SCS_SCENE_COLOR_HDR:
# r.AntiAliasingMethod does not provide TAA for this linear capture source.
# The caller must persist each capture's ViewState and explicitly average eight
# actual captures. VolumetricCloud.usf uses StateFrameIndexMod8 for blue noise.
# VRT=0 avoids cloud history/low-resolution reconstruction between faces/passes.
# These settings are costly: capture one face at a time and downsample the
# linear 2K average to 1K. They do not change light, atmosphere or material look.


class QualityApplyError(RuntimeError):
    """Application failed; report includes before state and rollback results."""

    def __init__(self, report):
        self.report = report
        self.state = report.get("before")
        super().__init__("Cloud bake quality failed: " + "; ".join(report["errors"]))


def _number(value, kind):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite quality value")
    if kind == "int":
        if not number.is_integer():
            raise ValueError("Expected integer quality value")
        return int(number)
    return number


def _read_cvar(name, kind):
    # Typed native getters return zero for missing variables; detect absence
    # separately so an unsupported zero-valued setting cannot silently pass.
    if not unreal.SystemLibrary.get_console_variable_string_value(name):
        raise RuntimeError("Console variable unavailable: " + name)
    getter = (unreal.SystemLibrary.get_console_variable_int_value if kind == "int"
              else unreal.SystemLibrary.get_console_variable_float_value)
    return _number(getter(name), kind)


def _write_cvar(name, kind, value):
    value = _number(value, kind)
    text = str(value) if kind == "int" else format(value, ".17g")
    # KismetSystemLibrary.cpp routes CVars through IConsoleManager even without
    # a WorldContext. This also permits restoration after an actor/world closes.
    unreal.SystemLibrary.execute_console_command(None, name + " " + text)


def _same(actual, expected):
    if isinstance(actual, int) and isinstance(expected, int):
        return actual == expected
    return math.isclose(float(actual), float(expected), rel_tol=1e-6, abs_tol=1e-6)


def _cloud_path(cloud):
    if not isinstance(cloud, unreal.VolumetricCloudComponent) or not unreal.SystemLibrary.is_valid(cloud):
        raise ValueError("A valid native VolumetricCloudComponent is required")
    return cloud.get_path_name()


def snapshot(cloud):
    """Read a JSON-serializable state; failure occurs before any mutation."""
    path = _cloud_path(cloud)
    components = {}
    for prop, setter, _ in _COMPONENTS:
        if not callable(getattr(cloud, setter, None)):
            raise RuntimeError("Native cloud setter unavailable: " + setter)
        components[prop] = _number(cloud.get_editor_property(prop), "float")
    return {
        "schema_version": 1,
        "cloud_path": path,
        "cvars": {name: _read_cvar(name, kind) for name, kind, _ in _CVARS},
        "components": components,
    }


def apply(cloud, profile="native"):
    """Apply and validate the profile; return a serializable report.

    On failure, best-effort rollback runs before QualityApplyError is raised.
    The exception's state/report remain usable by the caller's finally block.
    """
    if profile not in ("native", "cubeless_svt"):
        raise ValueError("Unknown cloud capture quality profile")
    cvars, components = _CVARS, _COMPONENTS
    if profile == "cubeless_svt":
        # The 32-SVT density graph is much heavier than the native noise source.
        # Keep the existing 2K / eight-capture accumulation, with a bounded ray
        # budget. All original snapshot/readback/restoration paths stay shared.
        limits = {"r.VolumetricCloud.ViewRaySampleMaxCount": 512.0,
                  "r.VolumetricCloud.ReflectionRaySampleMaxCount": 512.0,
                  "r.VolumetricCloud.Shadow.ViewRaySampleMaxCount": 80.0,
                  "r.VolumetricCloud.Shadow.ReflectionRaySampleMaxCount": 80.0,
                  "r.VolumetricCloud.SampleClampCount": 512}
        cvars = tuple((n, k, limits.get(n, v)) for n, k, v in _CVARS)
        components = tuple((n, setter, 0.5 if n.startswith("shadow_") else 16.0/3.0)
                           for n, setter, _ in _COMPONENTS)
    report = {
        "ok": False,
        "profile": profile,
        "before": snapshot(cloud),
        "requested": {
            "cvars": {name: value for name, _, value in cvars},
            "components": {prop: value for prop, _, value in components},
        },
        "applied": {"cvars": {}, "components": {}},
        "readback": {"cvars": {}, "components": {}},
        "errors": [],
    }
    try:
        for name, kind, value in cvars:
            _write_cvar(name, kind, value)
            report["applied"]["cvars"][name] = value
        for prop, setter, value in components:
            getattr(cloud, setter)(value)
            report["applied"]["components"][prop] = value
        current = snapshot(cloud)
        report["readback"] = {key: current[key] for key in ("cvars", "components")}
        for group in ("cvars", "components"):
            for name, expected in report["requested"][group].items():
                actual = report["readback"][group][name]
                if not _same(actual, expected):
                    report["errors"].append("{}: requested {}, read {}".format(name, expected, actual))
        if report["errors"]:
            raise RuntimeError("Quality readback did not match the requested profile")
        report["ok"] = True
        return report
    except Exception as exc:
        report["errors"].append(str(exc))
        report["rollback"] = restore(cloud, report["before"])
        raise QualityApplyError(report) from exc


def restore(cloud, state):
    """Attempt every saved field independently; return errors instead of raising.

    Global CVars are restored even if the original component no longer exists.
    Native console APIs restore values, not the original console SetBy priority.
    """
    report = {"ok": False, "restored": {"cvars": {}, "components": {}},
              "readback": {"cvars": {}, "components": {}}, "errors": []}
    if not isinstance(state, dict) or state.get("schema_version") != 1:
        report["errors"].append("Invalid cloud quality snapshot")
        return report

    # Validate identity before touching a component; another map's component
    # must never receive a previous actor's settings.
    component_error = None
    try:
        if _cloud_path(cloud) != state.get("cloud_path"):
            raise ValueError("Cloud component does not match the snapshot")
    except Exception as exc:
        component_error = str(exc)

    for prop, setter, _ in _COMPONENTS:
        try:
            if component_error:
                raise ValueError(component_error)
            expected = _number(state["components"][prop], "float")
            getattr(cloud, setter)(expected)
            actual = _number(cloud.get_editor_property(prop), "float")
            report["readback"]["components"][prop] = actual
            if not _same(actual, expected):
                raise RuntimeError("Expected {}, read {}".format(expected, actual))
            report["restored"]["components"][prop] = expected
        except Exception as exc:
            report["errors"].append(prop + ": " + str(exc))

    for name, kind, _ in _CVARS:
        try:
            expected = _number(state["cvars"][name], kind)
            _write_cvar(name, kind, expected)
            actual = _read_cvar(name, kind)
            report["readback"]["cvars"][name] = actual
            if not _same(actual, expected):
                raise RuntimeError("Expected {}, read {}".format(expected, actual))
            report["restored"]["cvars"][name] = expected
        except Exception as exc:
            report["errors"].append(name + ": " + str(exc))
    report["ok"] = not report["errors"]
    return report
