"""Editor tool for baking a horizontal, single-view foliage LOD."""
import math
from pathlib import Path

import unreal as ue


ROOT = "/Game/Study/ImpostorTest/Generated"
TILE = 256
GUTTER = 4
ATLAS_COLUMNS = 8
ATLAS_ROWS = 4
VIEWS = ATLAS_COLUMNS * ATLAS_ROWS
ROWS = 8
LOD_SCREEN_SIZE = 0.12
MAX_STATIC_MESH_LODS = 8  # UE 5.8 StaticMeshResources.h
ASSETS = ue.EditorAssetLibrary
WIDGET_PATH = "/Game/Study/ImpostorTest/Tools/EUW_TreeImpostorBaker"


def check_normal_capture(actors, camera, world):
    # Preview shader platforms can override the project setting. A known -X face
    # distinguishes a signed world normal from the forward path's HDR scene color.
    capture = camera.capture_component2d
    probe = target = None
    try:
        probe = actors.spawn_actor_from_object(ue.load_asset("/Engine/BasicShapes/Cube"), ue.Vector(), transient=True)
        center = probe.get_actor_bounds(False)[0]
        camera.set_actor_location_and_rotation(center - ue.Vector(300, 0, 0), ue.Rotator(), False, True)
        capture.ortho_width = 128
        capture.show_only_actor_components(probe)
        capture.capture_source = ue.SceneCaptureSource.SCS_NORMAL
        target = ue.RenderingLibrary.create_render_target2d(world, 16, 16, ue.TextureRenderTargetFormat.RTF_RGBA32F)
        capture.texture_target = target
        capture.capture_scene()
        pixel = ue.RenderingLibrary.read_render_target_raw_pixel(world, target, 8, 8, False)
        if not (pixel.r < -0.95 and abs(pixel.g) < 0.1 and abs(pixel.b) < 0.1):
            raise ValueError("현재 렌더링 경로에서 월드 노멀을 캡처할 수 없습니다. 데스크톱 디퍼드 렌더러에서 베이크하세요.")
    finally:
        capture.texture_target = None
        capture.clear_show_only_components()
        if target:
            ue.RenderingLibrary.release_render_target2d(target)
        if probe:
            actors.destroy_actor(probe)


def capture_frames(mesh, center, width):
    import numpy as np
    from PIL import Image

    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    selection = actors.get_selected_level_actors()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    source = camera = target = None
    source_type = ue.SceneCaptureSource
    library = ue.RenderingLibrary
    colors, normals = [], []
    try:
        # Identity transform makes the GBuffer world normal an object-space normal for this bake.
        source = actors.spawn_actor_from_object(mesh, ue.Vector(), ue.Rotator(), transient=True)
        component = source.static_mesh_component
        component.set_forced_lod_model(1)
        camera = actors.spawn_actor_from_class(ue.SceneCapture2D, ue.Vector(), transient=True)
        capture = camera.capture_component2d
        capture.capture_every_frame = False
        capture.capture_on_movement = False
        capture.projection_type = ue.CameraProjectionMode.ORTHOGRAPHIC
        capture.primitive_render_mode = ue.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST
        capture.show_flag_settings = [ue.EngineShowFlagsSetting(show_flag_name=k, enabled=False)
                                      for k in ("Atmosphere", "Fog", "VolumetricFog", "MotionBlur", "TemporalAA")]
        check_normal_capture(actors, camera, world)
        capture.ortho_width = width
        capture.show_only_actor_components(source)
        target = library.create_render_target2d(world, TILE, TILE, ue.TextureRenderTargetFormat.RTF_RGBA32F)
        capture.texture_target = target
        origin = source.get_actor_location() + center
        distance = width * 3

        def pixels(mode):
            capture.capture_source = mode
            capture.capture_scene()
            return library.read_render_target_raw(world, target, False)

        for view in range(VIEWS):
            angle = math.tau * view / VIEWS
            direction = ue.Vector(math.cos(angle), math.sin(angle), 0)
            camera.set_actor_location_and_rotation(origin + direction * distance,
                ue.Rotator(yaw=math.degrees(angle) + 180), False, True)
            depth = np.fromiter((p.r for p in pixels(source_type.SCS_SCENE_DEPTH)), np.float32)
            mask = (depth > 0) & (depth < distance + width)
            if not mask.any() or mask.all():
                raise RuntimeError(f"Invalid silhouette in view {view}: {int(mask.sum())} pixels")
            linear = np.clip([(p.r, p.g, p.b) for p in pixels(source_type.SCS_BASE_COLOR)], 0, 1)
            rgb = np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
            normal = np.array([(p.r, p.g, p.b) for p in pixels(source_type.SCS_NORMAL)], np.float32)
            lengths = np.linalg.norm(normal, axis=1)
            if np.median(lengths[mask]) < 0.5:
                raise RuntimeError(f"Missing GBuffer normals in view {view}; use a lit opaque or masked source")
            normal /= np.maximum(lengths[:, None], 1e-6)
            for frames, channels in ((colors, rgb), (normals, 0.5 + 0.5 * normal)):
                rgba = np.column_stack((channels, mask)).reshape(TILE, TILE, 4)
                frames.append(Image.fromarray(np.rint(np.clip(rgba, 0, 1) * 255).astype(np.uint8)))
        return colors, normals
    finally:
        if camera:
            camera.capture_component2d.texture_target = None
            actors.destroy_actor(camera)
        if source:
            actors.destroy_actor(source)
        if target:
            library.release_render_target2d(target)
        actors.set_selected_level_actors(selection)


def make_atlas(frames, filename, normal_map=False):
    import numpy as np
    from PIL import Image

    atlas = Image.new("RGBA", (ATLAS_COLUMNS * TILE, ATLAS_ROWS * TILE))
    bounds = []
    inner = TILE - 2 * GUTTER
    for i, frame in enumerate(frames):
        silhouette = np.asarray(frame)[:, :, 3]
        if not normal_map:
            for row in range(ROWS):
                columns = np.where(silhouette[row*TILE//ROWS:(row+1)*TILE//ROWS].max(axis=0) > 0)[0]
                bounds.append((max(0, int(columns[0])-2)/TILE, min(TILE, int(columns[-1])+3)/TILE)
                              if len(columns) else (0.5, 0.5))
        tile = Image.new("RGBA", (TILE, TILE))
        tile.paste(frame.resize((inner, inner), Image.Resampling.LANCZOS), (GUTTER, GUTTER))
        rgba = np.asarray(tile).copy()
        valid = rgba[:, :, 3] > 0
        for _ in range(GUTTER):
            padded = np.pad(valid, 1)
            extended = np.pad(rgba[:, :, :3], ((1,1),(1,1),(0,0)))
            count = np.zeros_like(valid, dtype=np.uint16)
            sums = np.zeros_like(rgba[:, :, :3], dtype=np.uint16)
            for y, x in ((1,0),(1,2),(0,1),(2,1)):
                nbr = padded[y:y+TILE,x:x+TILE]
                count += nbr
                sums += extended[y:y+TILE,x:x+TILE] * nbr[:, :, None]
            grow = ~valid & (count > 0)
            rgba[grow, :3] = sums[grow] // count[grow, None]
            valid |= grow
        if normal_map:
            # Empty texels contribute approximately zero to the filtered, signed normal.
            rgba[~valid, :3] = 128
        atlas.paste(Image.fromarray(rgba), ((i % ATLAS_COLUMNS)*TILE, (i // ATLAS_COLUMNS)*TILE))
    filename.parent.mkdir(parents=True, exist_ok=True)
    (atlas.convert("RGB") if normal_map else atlas).save(filename)
    return bounds


def import_atlas(filename, folder, normal_map=False):
    task = ue.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = folder
    task.automated = True
    task.save = False
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = next((asset for asset in task.get_objects() if isinstance(asset, ue.Texture2D)), None)
    if not texture:
        raise RuntimeError("Atlas import did not produce a Texture2D")
    # Object-space RGB must retain the sign of Z, including downward-facing leaves.
    compression = ue.TextureCompressionSettings.TC_MASKS if normal_map else ue.TextureCompressionSettings.TC_DEFAULT
    texture.set_editor_property("compression_settings", compression)
    texture.set_editor_property("srgb", not normal_map)
    texture.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
    texture.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
    return texture


def build_material(folder, name, texture, normal_texture, center, width, bounds):
    edit = ue.MaterialEditingLibrary
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("tangent_space_normal", False)
    mat.set_editor_property("opacity_mask_clip_value", 0.33)

    def node(cls, x, y, **properties):
        result = edit.create_material_expression(mat, cls, x, y)
        for key, value in properties.items():
            result.set_editor_property(key, value)
        return result

    def connect(src, dst, pin="", out=""):
        if not edit.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError(f"Failed to connect {src.get_name()} to {dst.get_name()}.{pin}")

    def output(src, pin, out=""):
        if not edit.connect_material_property(src, out, pin):
            raise RuntimeError(f"Failed to connect {pin}")

    pos = ue.MaterialPositionTransformSource
    cam = node(ue.MaterialExpressionCameraPositionWS, -1250, 0)
    to_local = node(ue.MaterialExpressionTransformPosition, -1030, 0,
                    transform_source_type=pos.TRANSFORMPOSSOURCE_WORLD, transform_type=pos.TRANSFORMPOSSOURCE_INSTANCE)
    connect(cam, to_local)
    raw = node(ue.MaterialExpressionTextureCoordinate, -1000, 200)
    # Keep nine bits per edge so the exclusive right edge can reach 256.
    pairs = [str(round(lo*TILE) | (round(hi*TILE) << 9)) + "u" for lo, hi in bounds]
    shader = f"""
float2 toward = Cam.xy - float2({center.x:.9f},{center.y:.9f});
float2 dir = dot(toward,toward) > 1e-6 ? normalize(toward) : float2(1,0);
int view = ((int)floor(atan2(dir.y,dir.x) * {VIEWS / math.tau:.12f} + {VIEWS + 0.5})) % {VIEWS};
int row = min({ROWS-1}, (int)floor(UV.y * {ROWS}.0));
float v = (row + frac(UV.y * {ROWS}.0) * 2.0) / {ROWS}.0;
static const uint Edges[{VIEWS * ROWS}] = {{ {", ".join(pairs)} }};
uint bits = Edges[view*{ROWS} + row];
float x = lerp(float(bits & 511u), float(bits >> 9u), UV.x) / {TILE}.0;
float2 target = float2({center.x:.9f},{center.y:.9f}) + float2(dir.y,-dir.x) * ((x-0.5)*{width:.9f});
float2 tileUV = ({GUTTER}.0 + float2(x,v)*{TILE-2*GUTTER}.0)/{TILE}.0;
return float4(target, (float2(view%{ATLAS_COLUMNS},view/{ATLAS_COLUMNS})+tileUV)/float2({ATLAS_COLUMNS},{ATLAS_ROWS}));
"""
    inputs = []
    for pin in ("Cam", "UV"):
        item = ue.CustomInput()
        item.set_editor_property("input_name",pin)
        inputs.append(item)
    select = node(ue.MaterialExpressionCustom, -760, 0, code=shader, description="Select horizontal view and strip edges",
                  inputs=inputs,
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT4)
    connect(to_local, select, "Cam")
    connect(raw, select, "UV")
    target_xy = node(ue.MaterialExpressionComponentMask,-500,-190,r=True,g=True)
    connect(select,target_xy)
    vertex = node(ue.MaterialExpressionPreSkinnedPosition,-740,-450)
    z = node(ue.MaterialExpressionComponentMask,-510,-410,r=False,g=False,b=True,a=False)
    connect(vertex,z)
    target_pos = node(ue.MaterialExpressionAppendVector,-300,-180)
    connect(target_xy,target_pos,"A")
    connect(z,target_pos,"B")
    target_ws = node(ue.MaterialExpressionTransformPosition,-80,-180,
                     transform_source_type=pos.TRANSFORMPOSSOURCE_INSTANCE,transform_type=pos.TRANSFORMPOSSOURCE_WORLD)
    connect(target_pos,target_ws)
    initial_ws = node(ue.MaterialExpressionTransformPosition,-80,-420,
                      transform_source_type=pos.TRANSFORMPOSSOURCE_INSTANCE,transform_type=pos.TRANSFORMPOSSOURCE_WORLD)
    connect(vertex,initial_ws)
    delta = node(ue.MaterialExpressionSubtract,150,-180)
    connect(target_ws,delta,"A")
    connect(initial_ws,delta,"B")
    output(delta,ue.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    atlas_uv = node(ue.MaterialExpressionComponentMask,-480,170,r=False,g=False,b=True,a=True)
    connect(select,atlas_uv)
    varying = node(ue.MaterialExpressionVertexInterpolator,-250,170)
    connect(atlas_uv,varying)
    sample = node(ue.MaterialExpressionTextureSample,0,170,texture=texture)
    connect(varying,sample,"UVs")
    output(sample,ue.MaterialProperty.MP_BASE_COLOR)
    output(sample,ue.MaterialProperty.MP_OPACITY_MASK,"A")
    normal_sample = node(ue.MaterialExpressionTextureSample, 0, 450, texture=normal_texture,
                         sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    connect(varying, normal_sample, "UVs")
    # Columns of the inverse transform give the inverse-transpose normal transform,
    # including per-instance rotation and non-uniform scale.
    pins = []
    for label in ("Encoded", "AxisX", "AxisY", "AxisZ"):
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", label)
        pins.append(pin)
    transform_normal = node(ue.MaterialExpressionCustom, 400, 550,
        description="Object normal to world normal", inputs=pins,
        output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3,
        code="float3 n = Encoded * 2 - 1;\nreturn normalize(float3(dot(n, AxisX), dot(n, AxisY), dot(n, AxisZ)));")
    connect(normal_sample, transform_normal, "Encoded")
    for i, axis in enumerate(("AxisX", "AxisY", "AxisZ")):
        basis = node(ue.MaterialExpressionConstant3Vector, -480, 700 + 160*i,
                     constant=ue.LinearColor(float(i==0), float(i==1), float(i==2), 1))
        inverse = node(ue.MaterialExpressionTransform, -180, 700 + 160*i,
                       transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                       transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_INSTANCE)
        connect(basis, inverse)
        connect(inverse, transform_normal, axis)
    output(transform_normal, ue.MaterialProperty.MP_NORMAL)
    mat.set_editor_property("used_with_instanced_static_meshes",True)
    edit.recompile_material(mat)
    return mat


def build_card(folder, name, center, width, material):
    vertices, uvs, triangles = [], [], []
    for row in range(ROWS):
        first = len(vertices)
        for lower, side in ((0,0),(0,1),(1,0),(1,1)):
            v = (row + lower) / ROWS
            vertices.append(ue.Vector(center.x, center.y+(0.5-side)*width, center.z+(0.5-v)*width))
            uvs.append(ue.Vector2D(side, (row+0.5*lower)/ROWS))
        triangles.extend((ue.IntVector(first,first+1,first+2),ue.IntVector(first+1,first+3,first+2)))
    buffers = ue.GeometryScriptSimpleMeshBuffers(vertices=vertices,uv0=uvs,triangles=triangles,
                                                 normals=[ue.Vector(1,0,0)]*len(vertices))
    dynamic = ue.DynamicMesh()
    dynamic.append_buffers_to_mesh(buffers)
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions(enable_collision=False, enable_nanite=False)
    card, _ = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dynamic, folder+"/"+name, options)
    if not card:
        raise RuntimeError("Strip mesh creation failed")
    card.set_material(0, material)
    ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).enable_section_cast_shadow(card,False,0,0)
    for key in ("positive_bounds_extension","negative_bounds_extension"):
        card.set_editor_property(key,ue.Vector(width/2,0,0))
    return card


def convert(mesh):
    if not isinstance(mesh, ue.StaticMesh):
        raise ValueError("Select one Static Mesh")
    if ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world():
        raise ValueError("플레이를 종료한 뒤 베이크하세요.")
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    lod_count = subsystem.get_lod_count(mesh)
    if not 1 <= lod_count < MAX_STATIC_MESH_LODS:
        raise ValueError(f"원본 LOD는 1~7개여야 카드 LOD를 추가할 수 있습니다. 현재 {lod_count}개입니다.")
    if ue.SystemLibrary.get_console_variable_bool_value("r.ForwardShading"):
        raise ValueError("Forward Shading이 켜져 있습니다. 데스크톱 디퍼드 렌더러에서 베이크하세요.")
    name = mesh.get_name()
    base = f"{ROOT}/{name}_{VIEWS}Views_Relit"
    folder, version = base, 1
    while ASSETS.does_directory_exist(folder):
        version += 1
        folder = f"{base}_{version:02d}"
    box = mesh.get_bounding_box()
    center = (box.min + box.max) * 0.5
    size = box.max - box.min
    width = 1.06 * max(math.hypot(size.x,size.y),size.z)
    if width < 0.01:
        raise ValueError("Mesh bounds are empty")
    colors, normals = capture_frames(mesh, center, width)
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    source_dir = project/"cubeless/studies/ImpostorTest/Source/Bakes"/folder.rsplit("/",1)[1]
    filename = source_dir/f"T_{name}_Horizontal{VIEWS}_BaseColor.png"
    normal_filename = source_dir/f"T_{name}_Horizontal{VIEWS}_ObjectNormals.png"
    bounds = make_atlas(colors, filename)
    make_atlas(normals, normal_filename, normal_map=True)
    ASSETS.make_directory(folder)
    try:
        texture = import_atlas(filename,folder)
        normal_texture = import_atlas(normal_filename, folder, normal_map=True)
        material = build_material(folder, f"M_{name}_Horizontal{VIEWS}_Lit", texture, normal_texture, center,width,bounds)
        card = build_card(folder,"SM_"+name+"_Card",center,width,material)
        combined = ASSETS.duplicate_asset(mesh.get_path_name().split(".")[0],folder+"/SM_"+name+"_LOD")
        if not combined:
            raise RuntimeError("Could not duplicate the source mesh")
        nanite = combined.get_editor_property("nanite_settings")
        if nanite.enabled:
            nanite.enabled = False
            combined.set_editor_property("nanite_settings",nanite)
        sizes = list(subsystem.get_lod_screen_sizes(combined))
        if len(sizes) != lod_count:
            raise RuntimeError("원본 LOD 수와 복제된 메시의 화면 크기 설정 수가 다릅니다.")
        far = subsystem.set_lod_from_static_mesh(combined,lod_count,card,0,False)
        if far != lod_count:
            raise RuntimeError("Could not append the card LOD")
        subsystem.enable_section_cast_shadow(combined,False,far,0)
        # A previous final LOD can have a zero threshold. Give it a reachable interval.
        for i in range(1, len(sizes)):
            if sizes[i] <= 0 or sizes[i] >= sizes[i-1]:
                sizes[i] = sizes[i-1]*0.5
        sizes.append(min(LOD_SCREEN_SIZE, sizes[-1]*0.5))
        if not subsystem.set_lod_screen_sizes(combined,sizes):
            raise RuntimeError("Could not set the new LOD screen size")
        slot = subsystem.get_lod_material_slot(combined,far,0)
        if combined.get_material(slot) != material:
            raise RuntimeError("Far LOD material mismatch")
        for asset in (texture,normal_texture,material,card,combined):
            if not ASSETS.save_loaded_asset(asset,False):
                raise RuntimeError("Could not save "+asset.get_path_name())
        return combined
    except Exception:
        ue.log_error("Conversion stopped. Partial output, if present, is isolated in "+folder)
        raise


def convert_selected():
    selected = ue.EditorUtilityLibrary.get_selected_assets()
    if len(selected) != 1 or not isinstance(selected[0], ue.StaticMesh):
        ue.EditorDialog.show_message("Tree Impostor", "Select one Static Mesh in the Content Browser.", ue.AppMsgType.OK)
        return
    try:
        result = convert(selected[0])
    except ValueError as error:
        ue.EditorDialog.show_message("Tree Impostor", str(error), ue.AppMsgType.OK)
        return
    ue.EditorAssetLibrary.sync_browser_to_objects([result.get_path_name()])
    ue.log("Horizontal impostor created: "+result.get_path_name())
    return result


def baker_widget():
    subsystem = ue.get_editor_subsystem(ue.EditorUtilitySubsystem)
    return subsystem.find_utility_widget_from_blueprint(ue.load_asset(WIDGET_PATH))


def pin_selected_source():
    widget = baker_widget()
    status = widget.find_child_widget_by_name("BakeStatus")
    selected = ue.EditorUtilityLibrary.get_selected_assets()
    if len(selected) != 1 or not isinstance(selected[0], ue.StaticMesh):
        status.set_text("콘텐츠 브라우저에서 스태틱 메시 하나를 선택하세요.")
        return
    mesh = selected[0]
    if mesh != widget.get_editor_property("SourceMesh"):
        widget.set_editor_property("SourceMesh", mesh, ue.PropertyAccessChangeNotifyMode.NEVER)
        widget.set_editor_property("ResultMesh", None, ue.PropertyAccessChangeNotifyMode.NEVER)
        widget.find_child_widget_by_name("ShowResult").set_is_enabled(False)
    label = widget.find_child_widget_by_name("BakeHint")
    label.set_text("원본 · " + mesh.get_name())
    label.set_tool_tip_text(mesh.get_path_name())
    status.set_text("수평 32방향 · 베이스 컬러 + 노멀")
    return mesh


def show_bake_result():
    result = baker_widget().get_editor_property("ResultMesh")
    if result:
        ASSETS.sync_browser_to_objects([result.get_path_name()])


def bake_from_widget():
    widget = baker_widget()
    status = widget.find_child_widget_by_name("BakeStatus")
    mesh = widget.get_editor_property("SourceMesh") or pin_selected_source()
    if not mesh:
        return
    selected_paths = [a.get_path_name() for a in ue.EditorUtilityLibrary.get_selected_assets()]
    folders = ue.EditorUtilityLibrary.get_selected_folder_paths()
    with ue.ScopedSlowTask(1, mesh.get_name() + " · 32방향 임포스터 베이크 중") as task:
        task.make_dialog(False)
        task.enter_progress_frame(1)
        try:
            result = convert(mesh)
        except ValueError as error:
            status.set_text(str(error))
            return
        except Exception as error:
            status.set_text("베이크 실패 · " + str(error))
            raise
        finally:
            # Interchange may select the last imported atlas in the Content Browser.
            current = [a.get_path_name() for a in ue.EditorUtilityLibrary.get_selected_assets()]
            if current != selected_paths:
                if selected_paths:
                    ASSETS.sync_browser_to_objects(selected_paths)
                elif folders:
                    ue.EditorUtilityLibrary.sync_browser_to_folders(folders)
    widget.set_editor_property("ResultMesh", result, ue.PropertyAccessChangeNotifyMode.NEVER)
    widget.find_child_widget_by_name("ShowResult").set_is_enabled(True)
    status.set_text("완료 · " + result.get_name() + "\n" + result.get_path_name().split(".")[0].rsplit("/", 1)[0])
    ue.log("Horizontal impostor created: " + result.get_path_name())
    return result


def register_menu():
    menus = ue.ToolMenus.get()
    entry = ue.ToolMenuEntry(name="BakeHorizontalTreeImpostor",type=ue.MultiBlockType.MENU_ENTRY)
    entry.set_label(f"Bake Horizontal Tree Impostor ({VIEWS} Views)")
    entry.set_tool_tip("Create a new mesh with an 8-strip far LOD. The selected mesh is preserved.")
    entry.set_string_command(ue.ToolMenuStringCommandType.PYTHON,"",
        "import runpy, unreal; from pathlib import Path; "
        "runpy.run_path(str(Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))/'Study/ImpostorTest/Tools/tree_impostor.py'))['convert_selected']()")
    menus.extend_menu("ContentBrowser.AssetContextMenu.StaticMesh").add_menu_entry("GetAssetActions",entry)
    launcher = ue.ToolMenuEntry(name="OpenTreeImpostorBaker", type=ue.MultiBlockType.MENU_ENTRY)
    launcher.set_label("나무 임포스터 베이커")
    launcher.set_string_command(ue.ToolMenuStringCommandType.PYTHON, "",
        f"import unreal; unreal.get_editor_subsystem(unreal.EditorUtilitySubsystem).spawn_and_register_tab(unreal.load_asset('{WIDGET_PATH}'))")
    menus.extend_menu("LevelEditor.MainMenu.Tools").add_menu_entry("EditorUtility", launcher)
    menus.refresh_all_widgets()
