"""RGB MoCap offline capture and animation-only Quinn import in Unreal Editor."""
import atexit
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
import uuid

import unreal


QUINN = "/Game/Characters/UE5_Mannequins/Meshes/SKM_Quinn"
DEFAULT_OUTPUT = "/Game/CubelessMocap/RGB"
_job = None
_review_tick = None
_last_status = "대기 중"


@unreal.uclass()
class CubelessRGBVideoOptions(unreal.Object):
    video = unreal.uproperty(unreal.FilePath, meta={"FilePathFilter": "mp4;mov;mkv;avi", "DisplayName": "원본 영상"})
    installation = unreal.uproperty(unreal.DirectoryPath, meta={"DisplayName": "RGB MoCap 설치 폴더"})
    start_seconds = unreal.uproperty(float, meta={"DisplayName": "시작 (초)", "ClampMin": "0"})
    duration_seconds = unreal.uproperty(float, meta={"DisplayName": "길이 (초)", "ClampMin": "0.1", "ClampMax": "120"})
    moving_camera = unreal.uproperty(bool, meta={"DisplayName": "이동 카메라"})


@unreal.uclass()
class CubelessRGBImportOptions(unreal.Object):
    fbx = unreal.uproperty(unreal.FilePath, meta={"FilePathFilter": "fbx", "DisplayName": "Quinn 애니메이션 FBX"})


def _saved():
    return Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "CubelessRGBMoCap"


def _check_editor():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("PIE를 종료한 후 실행하세요.")
    if json.loads(unreal.CubelessMocapWindowLibrary.get_state()).get("busy"):
        raise RuntimeError("현재 Cubeless 모캡 계산이 끝난 뒤 실행하세요.")


def _status(message):
    global _last_status
    _last_status = message
    unreal.log("[Cubeless RGB MoCap] " + message)


def _output_name(stem):
    return "RGB_" + (re.sub(r"[^a-zA-Z0-9_]+", "_", stem).strip("_")[:48] or "Take") + "_Quinn"


def import_quinn(fbx, destination=DEFAULT_OUTPUT, *, name=None, open_asset=True):
    """Import a stock Quinn animation in a unique take folder without creating a mesh."""
    _check_editor()
    source = Path(fbx).expanduser().resolve(strict=True)
    if source.suffix.lower() != ".fbx" or not source.is_file():
        raise ValueError("Quinn FBX 파일을 지정하세요.")
    if not re.fullmatch(r"/Game(?:/[A-Za-z0-9_]+)+", destination):
        raise ValueError("대상 폴더에는 /Game 아래의 콘텐츠 경로를 지정하세요.")
    mesh = unreal.load_asset(QUINN)
    if not mesh:
        raise RuntimeError("기본 Quinn 메시를 찾을 수 없습니다. " + QUINN)
    skeleton = mesh.get_editor_property("skeleton")
    folder = destination + "/Take_" + uuid.uuid4().hex
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    shared = pipeline.common_skeletal_meshes_and_animations_properties
    shared.import_only_animations = True
    shared.skeleton = skeleton
    shared.add_curve_metadata_to_skeleton = False
    pipeline.animation_pipeline.import_animations = True
    pipeline.animation_pipeline.import_bone_tracks = True
    params = unreal.ImportAssetParameters()
    params.is_automated = True
    params.replace_existing = False
    params.destination_name = _output_name(name or source.stem)
    params.override_pipelines = [unreal.SoftObjectPath(pipeline.get_path_name())]
    manager = unreal.InterchangeManager.get_interchange_manager_scripted()
    created = manager.import_asset(folder, manager.create_source_data(str(source)), params) or []
    if len(created) != 1 or not isinstance(created[0], unreal.AnimSequence):
        raise RuntimeError(f"Quinn 애니메이션 한 개를 가져오지 못했습니다. 생성 결과 확인 경로: {folder}")
    anim = created[0]
    tracks = {str(bone) for bone in unreal.AnimationLibrary.get_animation_track_names(anim)}
    if (anim.get_editor_property("skeleton") != skeleton or anim.get_play_length() <= 0 or
            not {"root", "pelvis", "foot_l", "foot_r", "hand_l", "hand_r"}.issubset(tracks)):
        raise ValueError(f"스켈레톤 또는 애니메이션 길이를 확인하세요. {anim.get_path_name()}")
    anim.set_preview_skeletal_mesh(mesh)
    anim.set_retarget_source_asset(mesh)
    if not unreal.EditorAssetLibrary.save_loaded_asset(anim, only_if_is_dirty=False):
        raise RuntimeError(f"애니메이션 저장 실패: {anim.get_path_name()}")
    if open_asset:
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([anim])
    _status("Quinn 애니메이션 저장 완료 · " + anim.get_path_name())
    return anim


class Capture:
    def __init__(self, installation, video, start, duration, moving, destination):
        self.installation = Path(installation).expanduser().resolve(strict=True)
        self.python = self.installation / "runtime" / "python.exe"
        self.cli = self.installation / "cli_boot.py"
        if not self.python.is_file() or not self.cli.is_file():
            raise ValueError("RGBMoCapCLI.cmd와 설치된 runtime/python.exe가 있는 폴더를 지정하세요.")
        self.video = Path(video).expanduser().resolve(strict=True)
        if not self.video.is_file():
            raise ValueError("원본 영상 파일을 지정하세요.")
        if not math.isfinite(start) or not math.isfinite(duration) or start < 0 or not 0.1 <= duration <= 120:
            raise ValueError("시작은 0초 이상, 길이는 0.1~120초로 지정하세요.")
        if not re.fullmatch(r"/Game(?:/[A-Za-z0-9_]+)+", destination):
            raise ValueError("대상 콘텐츠 폴더를 확인하세요.")
        self.folder = _saved() / uuid.uuid4().hex
        self.folder.mkdir(parents=True)
        workspace = str(self.folder / "workspace")
        self.fbx = self.folder / "quinn.fbx"
        self.start = start
        self.duration = duration
        self.destination = destination
        reconstruct = ["reconstruct", str(self.video), "--model", "flowhmr", "--project", workspace,
                       "--start", str(start), "--end", str(start + duration), "--camera",
                       "moving" if moving else "static", "--no-hamer"]
        self.preflight = self.folder / "preflight.json"
        self.steps = iter([
            ("준비 확인", [*reconstruct, "--dry-run", "--json"]),
            ("FlowHMR 추론", reconstruct),
            ("Quinn FBX 내보내기", ["export", workspace, "--model", "flowhmr", "--fbx-profile",
                                   "ue5_mannequin", "--ue5-target", "quinn", "--output", str(self.fbx)]),
        ])
        self.process = None
        self.ticker = None
        self.log = self.folder / "capture.log"
        self.stage = ""

    def advance(self):
        step = next(self.steps, None)
        if step is None:
            return False
        self.stage, args = step
        output = self.preflight if self.stage == "준비 확인" else self.log
        with output.open("ab") as log:
            self.process = subprocess.Popen([str(self.python), "-I", "-X", "utf8", "-u", "-B", str(self.cli), *args],
                                            cwd=self.installation, stdout=log, stderr=subprocess.STDOUT,
                                            stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        _status(f"{self.stage} · {output}")
        return True

    def tick(self, _delta):
        if self.process.poll() is None:
            return
        try:
            if self.process.returncode:
                output = self.preflight if self.stage == "준비 확인" else self.log
                with output.open("rb") as stream:
                    stream.seek(max(0, output.stat().st_size - 2000))
                    tail = stream.read().decode("utf-8", "replace").strip()
                raise RuntimeError(f"{self.stage} 실패 ({self.process.returncode})\n{tail}\n{output}")
            if self.stage == "준비 확인":
                plan = json.loads(self.preflight.read_text(encoding="utf-8-sig"))
                missing = plan["missing_models"]
                if missing:
                    raise ValueError("RGB MoCap의 Model Manager에서 다음 파일을 준비하세요.\n" +
                                     "\n".join(missing) + "\n" + str(self.preflight))
            if self.advance():
                return
            # The user may have entered PIE while the external worker was running.
            if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
                _status(f"FBX 완료 · PIE 종료 후 Quinn FBX 가져오기를 사용하세요. {self.fbx}")
            else:
                anim = import_quinn(self.fbx, self.destination, name=self.video.stem)
                take = {"video": str(self.video), "start": self.start, "duration": self.duration,
                        "asset": anim.get_path_name(), "model": "flowhmr"}
                receipt = json.dumps(take, ensure_ascii=False, indent=2)
                (self.folder / "take.json").write_text(receipt, encoding="utf-8")
                temporary = self.folder / "latest.tmp"
                temporary.write_text(receipt, encoding="utf-8")
                temporary.replace(_saved() / "latest.json")
        except Exception as exc:
            _status(str(exc))
            unreal.log_error(str(exc))
        self.finish()

    def finish(self):
        global _job
        if self.ticker is not None:
            unreal.unregister_slate_post_tick_callback(self.ticker)
            self.ticker = None
        _job = None


def start_capture(installation, video, start, duration, moving_camera=False, destination=DEFAULT_OUTPUT):
    global _job
    _check_editor()
    if _job is not None:
        raise RuntimeError("RGB MoCap 작업이 이미 실행 중입니다.")
    task = Capture(installation, video, start, duration, moving_camera, destination)
    task.advance()
    _job = task
    task.ticker = unreal.register_slate_post_tick_callback(task.tick)
    return str(task.folder)


def cancel_capture():
    task = _job
    if task is None:
        return
    if task.process.poll() is None:
        result = subprocess.run(["taskkill.exe", "/PID", str(task.process.pid), "/T", "/F"],
                                capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode and task.process.poll() is None:
            raise RuntimeError(f"작업 취소 실패. 프로세스 {task.process.pid}의 상태를 확인하세요.")
    task.finish()
    _status("작업 취소 · " + str(task.folder))


def review_take(take):
    """Review an imported take against its source without replacing body/hand result slots."""
    global _review_tick
    _check_editor()
    if _review_tick is not None:
        raise RuntimeError("이전 영상 열기가 진행 중입니다.")
    lib = unreal.CubelessMocapWindowLibrary
    source = Path(take["video"]).resolve(strict=True)
    animation = unreal.load_asset(take["asset"])
    quinn = unreal.load_asset(QUINN)
    if not isinstance(animation, unreal.AnimSequence) or animation.get_editor_property("skeleton") != quinn.get_editor_property("skeleton"):
        raise ValueError("Quinn 애니메이션을 찾을 수 없습니다.")
    settings = lib.get_settings()
    opened = json.loads(lib.open_video(str(source)))
    if not opened["success"]:
        raise RuntimeError(opened["message"])
    deadline = time.monotonic() + 30

    def ready(_delta):
        global _review_tick
        try:
            state = json.loads(lib.get_state())
            if not state["window_open"] or state["busy"] or Path(state["video"]).resolve() != source:
                raise RuntimeError("편집 중인 영상 또는 작업이 변경되어 비교 열기를 중단했습니다.")
            if not state.get("media_ready") or state.get("seek_pending"):
                if time.monotonic() < deadline:
                    return
                raise RuntimeError("원본 영상을 열지 못했습니다. " + str(source))
            start = float(take["start"])
            result = json.loads(lib.set_range(start, start + float(take["duration"])))
            if not result["success"]:
                raise RuntimeError(result["message"])
            # ShowResult takes the previous CHMR range while either result slot is bound.
            # Detach them only during the synchronous range switch, then restore both.
            body = settings.get_editor_property("original_animation")
            hands = settings.get_editor_property("hand_flow_animation")
            previous = settings.get_editor_property("preview_animation")
            try:
                settings.set_editor_property("original_animation", None)
                settings.set_editor_property("hand_flow_animation", None)
                settings.set_editor_property("target_mesh", quinn)
                settings.set_editor_property("preview_animation", animation)
                switched = json.loads(lib.control("result"))
                if not switched["success"]:
                    settings.set_editor_property("preview_animation", previous)
                    raise RuntimeError(switched["message"])
            finally:
                settings.set_editor_property("original_animation", body)
                settings.set_editor_property("hand_flow_animation", hands)
            _status("원본 영상과 Quinn 결과 비교 · " + animation.get_name())
        except Exception as exc:
            _status(str(exc))
            unreal.log_error(str(exc))
        unreal.unregister_slate_post_tick_callback(_review_tick)
        _review_tick = None

    _review_tick = unreal.register_slate_post_tick_callback(ready)


def show(action):
    try:
        if action == "capture":
            options = CubelessRGBVideoOptions()
            settings = unreal.CubelessMocapWindowLibrary.get_settings()
            options.video = settings.get_editor_property("video")
            options.start_seconds = settings.get_editor_property("start_seconds")
            options.duration_seconds = settings.get_editor_property("duration_seconds")
            config = _saved() / "installation.txt"
            install = os.environ.get("RGBMOCAP_HOME", "")
            if config.is_file():
                install = config.read_text(encoding="utf-8").strip()
            options.installation = unreal.DirectoryPath(path=install)
            if unreal.EditorDialog.show_object_details_view("FlowHMR 영상 추출 · 기본 Quinn", options):
                install = options.installation.path
                start_capture(install, options.video.file_path, options.start_seconds, options.duration_seconds,
                              options.moving_camera)
                config.write_text(install, encoding="utf-8")
        elif action == "import":
            options = CubelessRGBImportOptions()
            if unreal.EditorDialog.show_object_details_view("Quinn FBX 가져오기", options):
                import_quinn(options.fbx.file_path)
        elif action == "cancel":
            cancel_capture()
        elif action == "review":
            receipt = _saved() / "latest.json"
            if not receipt.is_file():
                raise ValueError("완료된 RGB 영상 추출 결과가 없습니다.")
            review_take(json.loads(receipt.read_text(encoding="utf-8")))
        else:
            unreal.EditorDialog.show_message("Cubeless RGB MoCap", _last_status, unreal.AppMsgType.OK)
    except Exception as exc:
        _status(str(exc))
        unreal.EditorDialog.show_message("Cubeless RGB MoCap", str(exc), unreal.AppMsgType.OK)


def register_menu():
    menus = unreal.ToolMenus.get()
    menu = menus.extend_menu("LevelEditor.MainMenu.Tools")
    menus.remove_entry("LevelEditor.MainMenu.Tools", "Cubeless", "CubelessRGBMoCap")
    sub = menu.add_sub_menu("CubelessRGBMoCap", "Cubeless", "CubelessRGBMoCap", "Cubeless RGB MoCap", "Quinn 영상 모캡")
    for action, label in (("capture", "영상에서 Quinn 모캡 추출…"), ("review", "원본과 최근 추출 결과 비교"),
                          ("import", "Quinn FBX 가져오기…"),
                          ("status", "작업 상태"), ("cancel", "작업 취소")):
        entry = unreal.ToolMenuEntry(name="CubelessRGB_" + action, type=unreal.MultiBlockType.MENU_ENTRY)
        menus.remove_entry(sub.menu_name, "RGB", "CubelessRGB_" + action)
        entry.set_label(label)
        entry.set_string_command(unreal.ToolMenuStringCommandType.PYTHON, "", f"import cubeless_rgb_mocap as rgb; rgb.show('{action}')")
        sub.add_menu_entry("RGB", entry)
    menus.refresh_all_widgets()


atexit.register(cancel_capture)
