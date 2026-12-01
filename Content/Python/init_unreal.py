"""Project editor startup: animate the retarget comparison map in the editor."""
import retarget_preview_editor

retarget_preview_editor.install()

# Register the static-mesh study action when this editor opens.
from pathlib import Path
import runpy
import unreal

_impostor_tool = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())) / "Study/ImpostorTest/Tools/tree_impostor.py"
if _impostor_tool.is_file():
    runpy.run_path(str(_impostor_tool))["register_menu"]()
